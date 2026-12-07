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
- With the complimentary **Analyst key** (see below), the same client
  switches to the Pro host (`pro-api.coingecko.com`) and unlocks the
  onchain **megafilter**, token top-holders and deeper history.
- Data is attributed to CoinGecko in every brief, per the attribution
  guide. API keys are read from the environment only — never committed.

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

```bash
python3 agent/scout.py                    # live: 2 pages of new pools
python3 agent/scout.py --pages 3 --min-liquidity 5000 --min-tx 25
python3 agent/scout.py --offline-sample   # no network: bundled snapshot
# optional, after claiming hackathon access:
export COINGECKO_API_KEY=<your key>       # see .env.example
```

## What works now (verified 2026-12-06)

- Live end-to-end run: fetched 40 fresh Solana pools, verified mints
  on-chain, screened them (sample outcome: 1 watch, 39 dropped — most
  new pools fail the $10k liquidity floor within minutes of creation,
  which is the point), and wrote `output/brief.md` + `brief.json`.
- On-chain verification confirmed against real mints (e.g. supply and
  renounced mint/freeze authorities read correctly for Token-2022
  mints), with RPC retry/backoff and an honest "check unavailable"
  state — the brief never claims "renounced" without data.
- Offline mode reproduces a run from the bundled live snapshot.

## What's blocked on the API claim

The complimentary **Analyst key** (500k calls / 500 RPM, free until
31 Dec 2026) unlocks: onchain **megafilter** screening (filter server-
side instead of page-by-page), **top-holder concentration** (the one
due-diligence signal the free path can't provide), deeper pool history
for survival-rate scoring, and WebSocket streaming for a watch mode.
The client already supports the key; only the key itself is missing.

## Remaining steps

**User-side (only the user can do these):**
1. Create / sign in to a **Superteam Earn** profile (needed for the
   claim form and for the final submission).
2. Submit the **CoinGecko Analyst claim form** (Tally) **by 12 Dec
   2026, 23:59 UTC (13 Dec 06:59 WIB)**: fields are email (the key is
   emailed there), name, Superteam Earn profile link, country of
   residence; X handle and GitHub URL optional.
   Form: https://tally.so/r/4arjxO
3. When the key arrives by email, hand it over for local setup (it is
   stored only in a local `.env`, never committed).
4. Submit the finished project on Superteam Earn before **15 Dec
   2026, 23:59 UTC**, from the same Earn account.

**Agent-side (will be done once the key lands / on request):**
- Switch the client to Pro endpoints; add megafilter screening +
  top-holder concentration to the score.
- Add pool survival tracking (re-check yesterday's pools: still liquid?)
  and a scheduled daily-brief mode.
- Publish the public GitHub repo, record the ≤3-minute demo video
  script/walkthrough, add screenshots to this README, and prepare the
  Earn submission text (link, repo, video, README sections above).

## Scoring summary

Hard drops: liquidity < $10,000 · fewer than 25 transactions in 24h.
Score (100): liquidity 30 · activity 25 · authorities renounced 20 ·
buy pressure 15 · pool age 10. PASS ≥ 55, otherwise WATCH; every point
is explained in the brief's "Why" line.

_Not financial advice. Screening output only._
