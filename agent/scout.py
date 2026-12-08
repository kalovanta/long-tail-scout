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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coingecko import DataSource          # noqa: E402
from solana import get_mint_info          # noqa: E402
from rules import screen_pool             # noqa: E402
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=2)
    ap.add_argument("--min-liquidity", type=float, default=10_000)
    ap.add_argument("--min-tx", type=float, default=25)
    ap.add_argument("--offline-sample", action="store_true",
                    help="use data/sample snapshot instead of live fetch")
    args = ap.parse_args()

    ds = DataSource()
    pools = []
    if args.offline_sample:
        pools = load_sample().get("data", [])
        ds.served_from["sample://new_pools_solana"] = "offline sample"
    else:
        for page in range(1, args.pages + 1):
            payload = ds.new_pools_solana(page=page)
            pools.extend(payload.get("data", []))

    results = []
    seen_tokens = {}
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
        verdict, score, reasons, metrics = screen_pool(
            pool, mint_info=mint_info,
            min_liquidity=args.min_liquidity, min_tx=args.min_tx)
        results.append({"verdict": verdict, "score": score,
                        "reasons": reasons, "metrics": metrics,
                        "mint": mint_info})

    out_dir = os.path.join(ROOT, "output")
    os.makedirs(out_dir, exist_ok=True)
    counts = write_briefing(results,
                            os.path.join(out_dir, "brief.md"),
                            os.path.join(out_dir, "brief.json"),
                            ds.served_from)
    print(f"screened={len(results)} pass={counts['pass']} "
          f"watch={counts['watch']} drop={counts['drop']}")
    print(f"brief -> output/brief.md")


if __name__ == "__main__":
    main()
