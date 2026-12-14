#!/usr/bin/env python3
"""Long-Tail Scout — a Solana new-pool screening agent.

Pipeline (runs end to end, no paid key required):
  1. Fetch the newest Solana pools from CoinGecko's onchain API
     (GeckoTerminal public endpoints; Analyst key upgrades this to the
     Pro onchain endpoints when COINGECKO_API_KEY is set).
  2. For each pool's base token, inspect the SPL mint on Solana mainnet
     RPC: mint/freeze authority + supply.
  3. Screen with explicit rules (liquidity floor, activity floor,
     authority risks) and score 0-100 with a full reason trail.
  4. Write a Markdown + JSON brief to output/.

Usage:
  python3 agent/scout.py [--pages 2] [--min-liquidity 10000]
                         [--min-tx 25] [--offline-sample]
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coingecko import DataSource          # noqa: E402
from solana import get_mint_info          # noqa: E402
from rules import holder_concentration, screen_pool  # noqa: E402
from briefing import write_briefing       # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_dotenv():
    """Load KEY=VALUE pairs from the project .env (if present) into the
    environment, without overriding variables already set. Stdlib only,
    so `cp .env.example .env` is all a fresh checkout needs."""
    path = os.path.join(ROOT, ".env")
    if not os.path.exists(path):
        return
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()


def load_sample():
    path = os.path.join(ROOT, "data", "sample", "new_pools_solana.json")
    with open(path) as f:
        return json.load(f)


def _pool_address(pool):
    return ((pool.get("attributes") or {}).get("address")
            or pool.get("id", "").replace("solana_", ""))


def _pool_liquidity(pool):
    try:
        return float((pool.get("attributes") or {}).get("reserve_in_usd") or 0)
    except (TypeError, ValueError):
        return 0.0


def _pool_tx(pool):
    tx = ((pool.get("attributes") or {}).get("transactions") or {}).get("h24") or {}
    try:
        return float(tx.get("buys") or 0) + float(tx.get("sells") or 0)
    except (TypeError, ValueError):
        return 0.0


def load_history(path):
    """Load tracked PASS/WATCH pools, seeding from the previous brief."""
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    previous = os.path.join(ROOT, "output", "brief.json")
    history = {}
    if os.path.exists(previous):
        with open(previous) as f:
            brief = json.load(f)
        for result in brief.get("results", []):
            if result.get("verdict") not in ("PASS", "WATCH"):
                continue
            metrics = result.get("metrics") or {}
            address = metrics.get("address")
            if address:
                history[address] = {
                    "pool": metrics.get("pool"),
                    "address": address,
                    "first_seen": brief.get("generated_at"),
                    "last_seen": brief.get("generated_at"),
                    "observations": 1,
                    "last_verdict": result.get("verdict"),
                    "last_score": result.get("score"),
                    "last_liquidity_usd": metrics.get("liquidity_usd"),
                }
    return history


def save_history(path, history):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(history, f, indent=2, sort_keys=True)


def check_survival(ds, history, current_addresses, limit=10):
    """Re-check earlier PASS/WATCH pools absent from today's discovery."""
    checked_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    candidates = [entry for address, entry in history.items()
                  if address not in current_addresses
                  and entry.get("last_verdict") in ("PASS", "WATCH")]
    candidates.sort(key=lambda e: e.get("last_seen") or "", reverse=True)
    survival = []
    for entry in candidates[:limit]:
        previous_liquidity = float(entry.get("last_liquidity_usd") or 0)
        try:
            payload = ds.pool_solana(entry["address"])
            pool = payload.get("data") or {}
            current_liquidity = _pool_liquidity(pool)
            retention = (100.0 * current_liquidity / previous_liquidity
                         if previous_liquidity else 0.0)
            if current_liquidity >= max(1_000, previous_liquidity * 0.5):
                status = "survived"
            elif current_liquidity >= 1 and retention >= 1:
                status = "weakened"
            else:
                status = "liquidity gone"
        except Exception as exc:  # keep the brief honest, do not abort
            current_liquidity, retention = 0.0, 0.0
            status = f"re-check unavailable ({exc})"
        item = {
            "pool": entry.get("pool"),
            "address": entry["address"],
            "status": status,
            "first_seen": entry.get("first_seen"),
            "checked_at": checked_at,
            "previous_liquidity_usd": previous_liquidity,
            "current_liquidity_usd": current_liquidity,
            "liquidity_retention_pct": round(retention, 1),
        }
        survival.append(item)
        entry["last_checked"] = checked_at
        entry["survival_status"] = status
        entry["survival_liquidity_usd"] = current_liquidity
    return survival


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=2)
    ap.add_argument("--min-liquidity", type=float, default=10_000)
    ap.add_argument("--min-tx", type=float, default=25)
    ap.add_argument("--offline-sample", action="store_true",
                    help="use data/sample snapshot instead of live fetch")
    ap.add_argument("--no-megafilter", action="store_true",
                    help="skip Analyst/Pro megafilter discovery")
    ap.add_argument("--no-top-holders", action="store_true",
                    help="skip Analyst/Pro holder-concentration scoring")
    ap.add_argument("--output-dir", default=os.path.join(ROOT, "output"))
    ap.add_argument("--history-file",
                    default=os.path.join(ROOT, "data", "pool_history.json"))
    args = ap.parse_args()

    ds = DataSource()
    pools = []
    history = load_history(args.history_file)
    if args.offline_sample:
        pools = load_sample().get("data", [])
        ds.served_from["sample://new_pools_solana"] = "offline sample"
    else:
        for page in range(1, args.pages + 1):
            payload = ds.new_pools_solana(page=page)
            for pool in payload.get("data", []):
                pool["_discovery_source"] = "new_pools"
                pools.append(pool)
        if ds.api_key and not args.no_megafilter:
            try:
                payload = ds.megafilter_solana(
                    min_liquidity=args.min_liquidity, min_tx=args.min_tx)
                known = {_pool_address(pool) for pool in pools}
                for pool in payload.get("data", []):
                    if _pool_address(pool) not in known:
                        pool["_discovery_source"] = "pro_megafilter"
                        pools.append(pool)
                        known.add(_pool_address(pool))
            except Exception as exc:
                ds.served_from["pro://onchain/pools/megafilter"] = (
                    f"unavailable ({exc}); new_pools fallback used")

    # Pages and megafilter can overlap as pools move; screen each pool once.
    deduped, positions = [], {}
    for pool in pools:
        address = _pool_address(pool)
        if address and address in positions:
            if pool.get("_discovery_source") == "pro_megafilter":
                deduped[positions[address]] = pool
            continue
        if address:
            positions[address] = len(deduped)
        deduped.append(pool)
    pools = deduped

    results = []
    seen_tokens = {}
    seen_holders = {}
    for pool in pools:
        base = (pool.get("relationships", {}).get("base_token", {})
                .get("data", {}) or {}).get("id", "")
        mint_addr = base.replace("solana_", "") if base else None
        mint_info = None
        if mint_addr:
            if mint_addr not in seen_tokens:
                try:
                    seen_tokens[mint_addr] = get_mint_info(mint_addr)
                except Exception as e:  # RPC hiccup must not kill the run
                    seen_tokens[mint_addr] = {"address": mint_addr,
                                              "found": False, "error": str(e)}
                time.sleep(0.2)  # be polite to the public RPC
            mint_info = seen_tokens[mint_addr]
        holder_info = None
        candidate = (_pool_liquidity(pool) >= args.min_liquidity
                     and _pool_tx(pool) >= args.min_tx)
        if (candidate and mint_addr and ds.api_key
                and not args.offline_sample and not args.no_top_holders):
            if mint_addr not in seen_holders:
                try:
                    seen_holders[mint_addr] = holder_concentration(
                        ds.top_holders_solana(mint_addr))
                except Exception as exc:
                    seen_holders[mint_addr] = None
                    ds.served_from[
                        f"pro://top_holders/{mint_addr}"] = f"unavailable ({exc})"
            holder_info = seen_holders[mint_addr]
        verdict, score, reasons, metrics = screen_pool(
            pool, mint_info=mint_info, holder_info=holder_info,
            min_liquidity=args.min_liquidity, min_tx=args.min_tx)
        metrics["discovery_source"] = pool.get("_discovery_source", "sample")
        results.append({"verdict": verdict, "score": score,
                        "reasons": reasons, "metrics": metrics,
                        "mint": mint_info})

    survival = []
    if not args.offline_sample:
        current_addresses = {r["metrics"].get("address") for r in results}
        survival = check_survival(ds, history, current_addresses)
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        for result in results:
            if result["verdict"] not in ("PASS", "WATCH"):
                continue
            metrics = result["metrics"]
            address = metrics.get("address")
            if not address:
                continue
            entry = history.get(address, {
                "pool": metrics.get("pool"), "address": address,
                "first_seen": now, "observations": 0})
            entry.update({
                "pool": metrics.get("pool"), "last_seen": now,
                "observations": int(entry.get("observations") or 0) + 1,
                "last_verdict": result["verdict"],
                "last_score": result["score"],
                "last_liquidity_usd": metrics.get("liquidity_usd"),
            })
            history[address] = entry
        save_history(args.history_file, history)

    out_dir = args.output_dir
    os.makedirs(out_dir, exist_ok=True)
    counts = write_briefing(results,
                            os.path.join(out_dir, "brief.md"),
                            os.path.join(out_dir, "brief.json"),
                            ds.served_from, survival=survival)
    print(f"screened={len(results)} pass={counts['pass']} "
          f"watch={counts['watch']} drop={counts['drop']}")
    print(f"brief -> {os.path.join(out_dir, 'brief.md')}")
    if survival:
        print(f"survival_rechecked={len(survival)}")


if __name__ == "__main__":
    main()
