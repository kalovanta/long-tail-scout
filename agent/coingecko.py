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

    def get_json(self, url, cache_name, pro=False, max_age_s=900):
        """GET JSON with disk cache + one retry on 429/5xx."""
        path = os.path.join(CACHE_DIR, cache_name)
        if os.path.exists(path) and (time.time() - os.path.getmtime(path)) < max_age_s:
            with open(path) as f:
                self.served_from[url] = "cache"
                return json.load(f)
        last_err = None
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers=self._headers(pro))
                with urllib.request.urlopen(req, timeout=30) as r:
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
