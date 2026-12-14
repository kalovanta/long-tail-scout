"""Writes the daily brief: Markdown for humans, JSON for machines.

Every figure in the brief comes from a fetched payload or the Solana RPC;
each section names its source endpoint, per the track's grounding rule
("every number traceable to data rather than invented").
"""
import json
from datetime import datetime, timezone


def _usd(x):
    if x is None:
        return "n/a"
    if x >= 1_000_000:
        return f"${x/1_000_000:.2f}M"
    if x >= 1_000:
        return f"${x/1_000:.1f}k"
    return f"${x:,.2f}"


def write_briefing(results, out_md, out_json, sources, survival=None):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    passed = [r for r in results if r["verdict"] == "PASS"]
    watch = [r for r in results if r["verdict"] == "WATCH"]
    dropped = [r for r in results if r["verdict"] == "DROP"]
    lines = [
        "# Long-Tail Scout — Solana new-pool brief",
        f"_Generated {now} by the Long-Tail Scout agent._",
        "",
        f"Screened **{len(results)}** new Solana pools: "
        f"**{len(passed)} pass**, {len(watch)} watch, {len(dropped)} dropped.",
        "",
    ]
    for title, group in (("## ✅ Pass", passed), ("## 👀 Watch", watch)):
        lines.append(title)
        if not group:
            lines.append("_None this run._")
        for r in sorted(group, key=lambda x: -x["score"]):
            m = r["metrics"]
            lines += [
                f"### {m['pool']} — score {r['score']}/100",
                f"- Pool: `{m['address']}` on {m['dex']} · age "
                f"{(m['age_hours'] or 0):.1f}h · created {m['created_at']}",
                f"- Price {_usd(m['price_usd'])} · liquidity {_usd(m['liquidity_usd'])}"
                f" · 24h volume {_usd(m['volume_24h_usd'])} · FDV {_usd(m['fdv_usd'])}",
                f"- Flow: {m['buys_24h']:.0f} buys / {m['sells_24h']:.0f} sells in 24h",
            ]
            mi = r.get("mint") or {}
            if mi.get("is_token_mint"):
                lines.append(
                    f"- Mint `{mi['address']}`: supply {mi.get('supply', 0):,.2f}, "
                    f"mint authority {'LIVE ⚠️' if mi.get('mint_authority') else 'renounced'}, "
                    f"freeze authority {'LIVE ⚠️' if mi.get('freeze_authority') else 'renounced'}")
            elif mi:
                lines.append(
                    f"- Mint `{mi.get('address', '?')}`: on-chain check unavailable"
                    f" ({mi.get('error', 'not a token mint')}) — not scored as renounced")
            holders = m.get("holder_concentration") or {}
            if holders.get("holders_returned"):
                lines.append(
                    f"- Holder concentration: top holder "
                    f"{holders.get('top1_pct', 0):.1f}%, top 10 "
                    f"{holders.get('top10_pct', 0):.1f}% "
                    f"(CoinGecko Pro top_holders)")
            lines.append("- Why: " + "; ".join(r["reasons"]))
            lines.append("")
    lines += ["## 🗑 Dropped (first failing rule)"]
    if not dropped:
        lines.append("_None this run._")
    for r in dropped:
        lines.append(f"- {r['metrics']['pool']}: {r['reasons'][0]}")
    survival = survival or []
    lines += ["", "## Pool survival since earlier runs"]
    if not survival:
        lines.append("_No earlier PASS/WATCH pool was due for re-check this run._")
    for item in survival:
        lines.append(
            f"- {item.get('pool')}: **{item.get('status')}** — liquidity "
            f"{_usd(item.get('previous_liquidity_usd'))} → "
            f"{_usd(item.get('current_liquidity_usd'))} "
            f"({item.get('liquidity_retention_pct', 0):.0f}% retained; "
            f"first seen {item.get('first_seen')}, re-checked "
            f"{item.get('checked_at')})")
    lines += [
        "",
        "## Sources",
        "- Pool data: CoinGecko onchain (GeckoTerminal) `GET /networks/solana/new_pools`"
        " — data by CoinGecko.",
        "- Advanced discovery (Analyst/Pro): CoinGecko `GET /onchain/pools/megafilter`.",
        "- Holder concentration (Analyst/Pro): CoinGecko "
        "`GET /onchain/networks/solana/tokens/{address}/top_holders`.",
        "- Survival re-checks: CoinGecko onchain pool-by-address endpoint.",
        "- Mint authorities & supply: Solana mainnet RPC `getAccountInfo`.",
    ]
    for url, how in sources.items():
        lines.append(f"- `{url}` served: {how}")
    lines += ["", "_Not financial advice. Screening output only._", ""]
    with open(out_md, "w") as f:
        f.write("\n".join(lines))
    with open(out_json, "w") as f:
        json.dump({"generated_at": now, "results": results,
                   "survival": survival, "sources": sources},
                  f, indent=2, default=str)
    return {"pass": len(passed), "watch": len(watch), "drop": len(dropped)}
