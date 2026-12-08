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
  wired in the client for market context (roadmap: category context for
  each surviving token).
- With the complimentary **Analyst key** claimed for this hackathon
  (active until 31 Dec 2026), the same client switches CoinGecko REST
  calls to the Pro host (`pro-api.coingecko.com`, header
  `x-cg-pro-api-key`) for higher rate limits; onchain screening runs on
  the GeckoTerminal endpoints above. Roadmap on the Pro plan: onchain
  megafilter screening and token top-holder concentration.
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
output/         brief.md / brief.json from the latest run
```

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

## What works now (verified 2026-12-08)

- Live end-to-end run on 2026-12-08 (13:05 UTC; the brief from this
  exact run is in `output/`): fetched **40 fresh Solana pools** (both
  pages served **live**, not cache), verified all 40 candidate mints
  on-chain via Solana RPC, screened them — **0 pass, 3 watch,
  37 dropped** — and wrote `output/brief.md` + `brief.json`.
  36 of the 37 drops failed the $10k liquidity floor within minutes of
  pool creation, which is exactly the long-tail problem this agent
  exists to surface. The three survivors (ROOJNG/SOL, score 47.8;
  CASH/SOL, 42.9; SPACEDOG/SOL, 35.8) each earned the full 20
  authority points: mint and freeze authorities read **renounced**
  directly from the mint accounts.
- Sample terminal output from that run:

  ```
  $ python3 agent/scout.py
  screened=40 pass=0 watch=3 drop=37
  brief -> output/brief.md
  ```

- On-chain verification confirmed against real mints (supply and
  renounced mint/freeze authorities read correctly for Token-2022
  mints), with RPC retry/backoff and an honest "check unavailable"
  state — the brief never claims "renounced" without data.
- Offline mode reproduces a run from the bundled live snapshot
  (`--offline-sample`, verified in a clean environment).
- The claimed **Analyst key** is configured (local `.env` only) and the
  client is verified to select the Pro host when it is present.
- **Demo video:** `demo.mp4` in this project — a narrated walkthrough
  of a real end-to-end run (no mock data).

## Status & remaining steps

- ✅ CoinGecko Analyst claim submitted and key received (Analyst plan,
  free until 31 Dec 2026); key lives only in a local, gitignored
  `.env`.
- ✅ Public GitHub repo published; agent runs live end-to-end; demo
  video recorded.
- **Remaining (account-holder only):** upload `demo.mp4` (YouTube/Loom)
  for the submission's video link, and submit the project on
  **Superteam Earn** before **15 Dec 2026, 23:59 UTC** from the
  holder's Earn account. Draft submission answers: `SUBMISSION.md`.
- Roadmap: Pro onchain megafilter screening, top-holder concentration
  in the score, pool survival tracking (re-check yesterday's pools),
  and a scheduled daily-brief mode.

## Scoring summary

Hard drops: liquidity < $10,000 · fewer than 25 transactions in 24h.
Score (100): liquidity 30 · activity 25 · authorities renounced 20 ·
buy pressure 15 · pool age 10. PASS ≥ 55, otherwise WATCH; every point
is explained in the brief's "Why" line.

_Not financial advice. Screening output only._
