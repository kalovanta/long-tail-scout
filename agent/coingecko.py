"""CoinGecko data client (stdlib only).

Data paths, in priority order:
1. If COINGECKO_API_KEY is set (the complimentary Analyst key from the
   hackathon claim form), use the Pro host for CoinGecko REST and the
   onchain endpoints.
2. Otherwise use the free public paths, which need no key:
   - CoinGecko public API  https://api.coingecko.com/api/v3
   - GeckoTerminal public API https://api.geckoterminal.com/api/v2
     (CoinGecko's onchain data product; Solana pools/tokens/trades)

Every response is cached to data/cache/ so runs are reproducible and the
agent can fall back to the last good snapshot when rate-limited.
"""
import json
import os
import time
import urllib.parse
import urllib.request
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_DIR = os.path.join(ROOT, "data", "cache")

CG_PUBLIC = "https://api.coingecko.com/api/v3"
CG_PRO = "https://pro-api.coingecko.com/api/v3"
GT_PUBLIC = "https://api.geckoterminal.com/api/v2"


class DataSource:
    def __init__(self):
        self.api_key = os.environ.get("COINGECKO_API_KEY", "").strip()
        self.cg_base = CG_PRO if self.api_key else CG_PUBLIC
        os.makedirs(CACHE_DIR, exist_ok=True)
        self.served_from = {}  # url -> "live" | "cache"

    def _headers(self, pro=False):
        h = {"Accept": "application/json", "User-Agent": "longtail-scout/0.1"}
        if pro and self.api_key:
            h["x-cg-pro-api-key"] = self.api_key
        return h

    def get_json(self, url, cache_name, pro=False, max_age_s=900,
                 timeout=30, attempts=3):
        """GET JSON with disk cache + bounded retries."""
        path = os.path.join(CACHE_DIR, cache_name)
        if os.path.exists(path) and (time.time() - os.path.getmtime(path)) < max_age_s:
            with open(path) as f:
                self.served_from[url] = "cache"
                return json.load(f)
        last_err = None
        for attempt in range(attempts):
            try:
                req = urllib.request.Request(url, headers=self._headers(pro))
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    payload = json.loads(r.read().decode("utf-8"))
                with open(path, "w") as f:
                    json.dump(payload, f)
                self.served_from[url] = "live"
                return payload
            except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
                last_err = e
                time.sleep(2 * (attempt + 1))
        if os.path.exists(path):  # stale cache beats no data
            with open(path) as f:
                self.served_from[url] = "cache(stale)"
                return json.load(f)
        raise RuntimeError(f"GET failed for {url}: {last_err}")

    # --- CoinGecko (market data) ---
    def trending(self):
        return self.get_json(f"{self.cg_base}/search/trending", "cg_trending.json", pro=bool(self.api_key))

    def markets(self, ids):
        q = ",".join(ids)
        return self.get_json(
            f"{self.cg_base}/coins/markets?vs_currency=usd&ids={q}",
            f"cg_markets_{abs(hash(q))}.json", pro=bool(self.api_key))

    # --- GeckoTerminal (CoinGecko onchain: Solana pools) ---
    def new_pools_solana(self, page=1):
        return self.get_json(
            f"{GT_PUBLIC}/networks/solana/new_pools?page={page}",
            f"gt_new_pools_solana_{page}.json")

    def trending_pools_solana(self, page=1):
        return self.get_json(
            f"{GT_PUBLIC}/networks/solana/trending_pools?page={page}",
            f"gt_trending_pools_solana_{page}.json")

    def token_info_solana(self, address):
        return self.get_json(
            f"{GT_PUBLIC}/networks/solana/tokens/{address}/info",
            f"gt_token_info_{address}.json")

    # --- CoinGecko Pro onchain (Analyst plan and above) ---
    def megafilter_solana(self, page=1, min_liquidity=10_000, min_tx=25,
                          max_age_hours=24, max_top10_pct=80):
        """Advanced server-side pool screening via the Pro megafilter.

        The public new-pools feed remains the wide net; megafilter adds
        young Solana pools that already clear liquidity/activity floors
        and are not dominated by their ten largest holders.
        """
        if not self.api_key:
            raise RuntimeError("COINGECKO_API_KEY is required for megafilter")
        params = {
            "networks": "solana",
            "page": page,
            "sort": "pool_created_at_desc",
            "reserve_in_usd_min": min_liquidity,
            "tx_count_min": min_tx,
            "tx_count_duration": "24h",
            "pool_created_hour_max": max_age_hours,
            "top_10_holders_percentage_max": max_top10_pct,
            "include": "base_token,quote_token,dex",
        }
        query = urllib.parse.urlencode(params)
        return self.get_json(
            f"{CG_PRO}/onchain/pools/megafilter?{query}",
            f"cg_pro_megafilter_solana_{page}_{int(min_liquidity)}_{int(min_tx)}.json",
            pro=True, max_age_s=300, timeout=20, attempts=2)

    def top_holders_solana(self, address, holders=10):
        """Top-holder concentration for one Solana token (Pro/Analyst)."""
        if not self.api_key:
            raise RuntimeError("COINGECKO_API_KEY is required for top holders")
        safe = urllib.parse.quote(address, safe="")
        return self.get_json(
            f"{CG_PRO}/onchain/networks/solana/tokens/{safe}/top_holders"
            f"?holders={int(holders)}",
            f"cg_pro_top_holders_{address}.json", pro=True, max_age_s=900, timeout=20, attempts=2)

    def pool_solana(self, address):
        """Re-check one known pool for survival tracking.

        Uses the Pro onchain endpoint when a key is configured and the
        equivalent GeckoTerminal public endpoint otherwise.
        """
        safe = urllib.parse.quote(address, safe="")
        if self.api_key:
            try:
                return self.get_json(
                    f"{CG_PRO}/onchain/networks/solana/pools/{safe}",
                    f"cg_pro_pool_{address}.json", pro=True, max_age_s=300,
                    timeout=20, attempts=2)
            except RuntimeError:
                pass  # fall through to the equivalent public endpoint
        return self.get_json(
            f"{GT_PUBLIC}/networks/solana/pools/{safe}",
            f"gt_pool_{address}.json", max_age_s=300)
