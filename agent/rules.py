"""Screening rules for new Solana pools.

Every rule reads only fields that came back from the data source, and the
score keeps a full audit trail (points + reasons) so a human can see
exactly why a pool passed or was dropped. This mirrors the listing's
example #4 (new-pool scout): drop obvious risks, keep the rest, explain.
"""
from datetime import datetime, timezone

# Hard-drop thresholds (configurable in scout.py CLI flags)
MIN_LIQUIDITY_USD = 10_000      # below this, a pool is untradeable in size
MIN_TX_24H = 25                 # dead pools are not opportunities
MAX_TOP_POOL_SHARE = 1.01       # placeholder guard (kept for rule table)

# Scoring weights (max 100)
W_LIQUIDITY = 30
W_ACTIVITY = 25
W_BUY_PRESSURE = 15
W_AGE = 10
W_AUTHORITIES = 20


def _f(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def pool_age_hours(created_iso, now=None):
    if not created_iso:
        return None
    now = now or datetime.now(timezone.utc)
    try:
        dt = datetime.fromisoformat(created_iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    return max(0.0, (now - dt).total_seconds() / 3600.0)


def screen_pool(pool, mint_info=None, min_liquidity=MIN_LIQUIDITY_USD,
                min_tx=MIN_TX_24H):
    """Return (verdict, score, reasons, metrics).

    verdict: 'PASS' | 'WATCH' | 'DROP'
    """
    a = pool.get("attributes", {})
    rel = pool.get("relationships", {})
    tx = (a.get("transactions") or {}).get("h24", {}) or {}
    buys, sells = _f(tx.get("buys")), _f(tx.get("sells"))
    tx_total = buys + sells
    liquidity = _f(a.get("reserve_in_usd"))
    vol24 = _f(((a.get("volume_usd") or {}).get("h24")))
    age_h = pool_age_hours(a.get("pool_created_at"))
    fdv = _f(a.get("fdv_usd"))
    reasons, score = [], 0.0

    metrics = {
        "pool": a.get("name"),
        "address": a.get("address"),
        "dex": (rel.get("dex", {}).get("data", {}) or {}).get("id"),
        "base_token": (rel.get("base_token", {}).get("data", {}) or {}).get("id", "").replace("solana_", ""),
        "price_usd": _f(a.get("base_token_price_usd")),
        "liquidity_usd": liquidity,
        "volume_24h_usd": vol24,
        "tx_24h": tx_total,
        "buys_24h": buys,
        "sells_24h": sells,
        "fdv_usd": fdv,
        "age_hours": age_h,
        "created_at": a.get("pool_created_at"),
    }

    # ---- hard drops ----
    if liquidity < min_liquidity:
        return "DROP", 0.0, [f"liquidity ${liquidity:,.0f} < floor ${min_liquidity:,}"], metrics
    if tx_total < min_tx:
        return "DROP", 0.0, [f"only {tx_total:.0f} tx in 24h (< {min_tx})"], metrics
    if mint_info and mint_info.get("is_token_mint") and mint_info.get("mint_authority"):
        reasons.append("RISK: mint authority still live (issuer can print supply)")
    if mint_info and mint_info.get("is_token_mint") and mint_info.get("freeze_authority"):
        reasons.append("RISK: freeze authority still live (issuer can freeze holders)")

    # ---- score ----
    liq_pts = min(W_LIQUIDITY, (liquidity / 250_000) * W_LIQUIDITY)
    score += liq_pts
    reasons.append(f"liquidity ${liquidity:,.0f} (+{liq_pts:.0f})")
    act_pts = min(W_ACTIVITY, (tx_total / 1500) * W_ACTIVITY)
    score += act_pts
    reasons.append(f"{tx_total:.0f} tx/24h (+{act_pts:.0f})")
    if tx_total > 0:
        ratio = buys / tx_total
        bp_pts = max(0.0, min(W_BUY_PRESSURE, (ratio - 0.35) / 0.3 * W_BUY_PRESSURE))
        score += bp_pts
        reasons.append(f"buy share {ratio:.0%} (+{bp_pts:.0f})")
    if age_h is not None:
        age_pts = W_AGE if age_h >= 24 else (W_AGE * 0.5 if age_h >= 6 else W_AGE * 0.2)
        score += age_pts
        reasons.append(f"pool age {age_h:.1f}h (+{age_pts:.0f})")
    if mint_info and mint_info.get("is_token_mint"):
        auth_pts = 0
        if not mint_info.get("mint_authority"):
            auth_pts += W_AUTHORITIES // 2
        if not mint_info.get("freeze_authority"):
            auth_pts += W_AUTHORITIES - W_AUTHORITIES // 2
        score += auth_pts
        reasons.append(f"authorities renounced score (+{auth_pts})")
    else:
        reasons.append("mint authority check unavailable (RPC)")

    verdict = "PASS" if score >= 55 else "WATCH"
    if any(r.startswith("RISK: mint") for r in reasons) and score < 70:
        verdict = "WATCH"
    return verdict, round(score, 1), reasons, metrics
