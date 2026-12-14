# Long-Tail Scout — a Solana new-pool screening agent

**Track:** Long Tail: AI Agents with CoinGecko Data (Superteam Earn × CoinGecko)
**Build window:** 1–15 Dec 2026 · **Submissions close:** 15 Dec 2026, 23:59 UTC
(16 Dec 06:59 WIB) · **Results:** 22 Dec 2026

## Concept

Thousands of new Solana pools appear every day; almost all are dust,
rugs-in-waiting, or dead on arrival. **Long-Tail Scout** is an autonomous
agent that screens the newest Solana pools the moment they appear, drops
the obvious risks with explicit rules, verifies each surviving token's
mint directly on-chain, and publishes a short daily brief in which every
number is traceable to the data behind it — the exact pattern the track
brief asks for (its example #4, the new-pool scout, plus the
due-diligence memo of example #1).

## How CoinGecko API is used

- **CoinGecko onchain data (GeckoTerminal endpoints)** — `GET
  /networks/solana/new_pools` supplies every pool screened: price,
  liquidity (`reserve_in_usd`), 24h volume, buy/sell transaction counts,
  FDV, pool creation time, DEX and base-token mint.
- **CoinGecko REST** — `GET /search/trending` and `/coins/markets` are
  wired in the client for market context.
- With the complimentary **Analyst key** claimed for this hackathon
  (active until 31 Dec 2026), the client uses the Pro host
  (`pro-api.coingecko.com`, header `x-cg-pro-api-key`) for:
  - `GET /onchain/pools/megafilter` — server-side discovery of young
    Solana pools already clearing liquidity/activity floors, merged and
    deduped with the new-pools feed;
  - `GET /onchain/networks/solana/tokens/{address}/top_holders` —
    top-1/top-10 holder concentration, worth 20 of the 100 score points
    when CoinGecko has holder data for the token;
  - pool-by-address re-checks for survival tracking (public
    GeckoTerminal fallback if Pro is unavailable).
- Data is attributed to CoinGecko in every brief, per the attribution
  guide. API keys are read from the environment / a local `.env` only —
  never committed (`.env` is gitignored; see `.env.example`).

## How Solana is used

- All screened markets are **Solana** pools and SPL / Token-2022 tokens.
- For every candidate token the agent queries **Solana mainnet RPC**
  (`getAccountInfo`) and parses the mint account itself: **mint
  authority** (can the issuer print more supply?), **freeze authority**
  (can they freeze your wallet?), supply and decimals. These on-chain
  facts carry 20 of the 100 score points and can flag a pool as a risk
  even when its market numbers look fine.

## Architecture

```
agent/
  scout.py      CLI entry point — fetch → verify → screen → brief
  coingecko.py  CoinGecko/GeckoTerminal client (stdlib only):
                free public paths by default, Pro host when
                COINGECKO_API_KEY is set; disk cache + backoff
  solana.py     SPL mint parser over public Solana JSON-RPC
  rules.py      hard-drop rules + 0–100 scoring with a reason trail
  briefing.py   Markdown + JSON brief writer (sources named per figure)
data/sample/    captured live snapshot for fully-offline runs
data/pool_history.json  local PASS/WATCH history for survival re-checks
output/         brief.md / brief.json from the latest run
docs/           brief screenshot from a real live run
DEMO_SCRIPT.md  ≤3-minute demo narration + shot list
```

![Long-Tail Scout live brief](docs/brief-screenshot.svg)

No dependencies: Python 3.11+ standard library only, so a judge can run
it straight from this README.

## Run it

Prerequisites: **Python 3.11+** and an internet connection (Solana RPC +
CoinGecko). Nothing to `pip install` — standard library only.

```bash
git clone https://github.com/kalovanta/long-tail-scout.git
cd long-tail-scout
python3 agent/scout.py                    # live: 2 pages of new pools
python3 agent/scout.py --pages 3 --min-liquidity 5000 --min-tx 25
python3 agent/scout.py --offline-sample   # no network: bundled snapshot
```

Optional — use a CoinGecko Analyst/Pro key (Pro REST host, higher rate
limits):

```bash
cp .env.example .env   # then paste your key into .env
python3 agent/scout.py # the key is loaded from .env automatically
```

Output lands in `output/brief.md` (human-readable) and
`output/brief.json` (machine-readable, full reason trail).

## What works now (verified 2026-12-14)

- Live end-to-end run on 2026-12-14 (03:35 UTC; the brief from this
  exact run is in `output/`): **56 deduped Solana pools screened —
  3 pass, 20 watch, 33 dropped**. Discovery merged 37 pools from the
  public new-pools pages with 19 additional pools from the Analyst/Pro
  **megafilter**; every source in the brief was served live.
- Top PASS results: WEIGHTS/SOL 60.8 (liquidity $97.9k), NBR/SOL 59.2
  ($90.1k), WEIGHTS/SOL 58.0 ($70.3k) — each with mint and freeze
  authorities read as renounced directly from the mint account.
- **Top-holder concentration is wired into scoring** via the Pro
  `top_holders` endpoint. Honest caveat from the live run: CoinGecko
  returned an empty holder list for these minutes-old tokens, so the
  brief records “no holders yet” and awards no concentration points
  instead of inventing a distribution. The scoring path is unit-tested
  with a populated payload.
- **Pool-survival tracking works across runs:** PASS/WATCH pools are
  stored in `data/pool_history.json` and re-checked on later runs. The
  14 Dec brief re-checked 8 earlier pools — e.g. SPACEDOG/SOL survived
  ($12.7k → $20.1k since 8 Dec), while ROOJNG/SOL and CASH/SOL had
  their liquidity gone.
- Sample terminal output from that run:

  ```
  $ python3 agent/scout.py
  screened=56 pass=3 watch=20 drop=33
  brief -> output/brief.md
  survival_rechecked=8
  ```

- Offline mode reproduces a run from the bundled snapshot
  (`--offline-sample`, verified 2026-12-14: 20 screened, 0 pass,
  2 watch, 18 dropped; mint checks still use Solana RPC).
- The claimed **Analyst key** is configured (local `.env` only) and was
  verified live against the Pro megafilter, top-holders, and pool
  endpoints. The key is never committed.
- **Demo video:** https://www.youtube.com/watch?v=2MAxJBqEASE
  (Unlisted, 2:09, narrated). Script: `DEMO_SCRIPT.md`.

## Status & remaining steps

- ✅ CoinGecko Analyst claim submitted and key received (Analyst plan,
  free until 31 Dec 2026); key lives only in a local, gitignored
  `.env`.
- ✅ Public GitHub repo published; agent runs live end-to-end; demo
  video uploaded; Pro megafilter, holder-concentration scoring, and
  pool-survival tracking implemented.
- **Remaining (account-holder only):** submit the project on
  **Superteam Earn** before **15 Dec 2026, 23:59 UTC** from the
  holder's Earn account. Ready-to-paste answers: `SUBMISSION.md`.
- Roadmap: scheduled daily-brief mode and category context per token.

## Scoring summary

Hard drops: liquidity < $10,000 · fewer than 25 transactions in 24h.
Score (100): liquidity 25 · activity 20 · authorities renounced 20 ·
holder concentration 20 · buy pressure 10 · pool age 5. PASS ≥ 55,
otherwise WATCH; a live mint/freeze authority or a ≥50% single holder
caps the verdict at WATCH unless the score is at least 70. Every point
is explained in the brief's "Why" line.

_Not financial advice. Screening output only._
