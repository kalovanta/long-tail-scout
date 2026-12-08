# Long Tail Scout — Superteam Earn submission (DRAFT)

**Track:** Long Tail: AI Agents with CoinGecko Data (Superteam Earn × CoinGecko)
**Deadline:** 15 Dec 2026, 23:59 UTC (16 Dec 06:59 WIB)
**Status:** package ready; NOT yet submitted — final submit needs the
account holder's Earn sign-in.

## Links for the submission form

- **Live link:** https://github.com/kalovanta/long-tail-scout
  The project is a runnable agent (Python 3.11+, stdlib only), not a
  hosted web app: the repo *is* the live artifact. It contains the full
  source, a bundled offline snapshot, and `output/brief.md` /
  `output/brief.json` produced by a real live run on 2026-12-08
  (13:05 UTC). A judge can clone it and reproduce a run from the
  README in under a minute.
- **GitHub repo:** https://github.com/kalovanta/long-tail-scout (public)
- **Demo video:** `demo.mp4` (2 min 09 s, narrated) is produced and
  sits in the project folder. The Earn form expects a hosted video
  link, so the remaining step is uploading `demo.mp4` to YouTube
  (unlisted is fine) or Loom and pasting that URL into the form.

## What it does — and for whom (Usefulness)

Thousands of new Solana pools launch every day; almost all are dust,
dead on arrival, or rugs-in-waiting, and no human can vet them at that
rate. **Long-Tail Scout** is an autonomous agent that gives Solana
traders, researchers, and small funds a trustworthy *first pass*: it
screens the newest pools the moment they appear, drops the obvious
risks with explicit rules, verifies each surviving token's mint
directly on-chain, and publishes a short brief in which every number
is traceable to its source. It answers the question every long-tail
participant asks daily — "is any of today's flood worth a second
look?" — in about 30 seconds, with receipts.

## How CoinGecko data drives it

CoinGecko's onchain data (GeckoTerminal endpoints) is the agent's only
market data source and drives every screening decision:

- `GET /networks/solana/new_pools` supplies every pool screened:
  price, liquidity (`reserve_in_usd`), 24h volume, buy/sell
  transaction counts, FDV, pool creation time, DEX, and base-token
  mint.
- Hard rules and the 0–100 score are computed *only* from these
  fields (liquidity 30 pts, activity 25, buy pressure 15, age 10).
- The client also wires CoinGecko REST (`/search/trending`,
  `/coins/markets`) and, with the hackathon's complimentary Analyst
  key, switches REST calls to the Pro host
  (`pro-api.coingecko.com`, `x-cg-pro-api-key` header). The key is
  configured locally (gitignored `.env`) and verified working.
- Every brief attributes its data to CoinGecko and records, per
  endpoint, whether the data was served live or from cache.

## How Solana is integrated

- All screened markets are Solana pools and SPL / Token-2022 tokens.
- For **every** candidate token the agent queries Solana mainnet RPC
  (`getAccountInfo`) and parses the mint account itself: **mint
  authority** (can the issuer print more supply?), **freeze
  authority** (can they freeze your wallet?), supply and decimals.
- These on-chain facts carry 20 of the 100 score points and can flag
  a pool as a risk even when its market numbers look fine. The brief
  never claims "renounced" without having read it from the chain —
  in the 2026-12-08 live run, all 40 mints were verified this way.

## Evidence — live run, 2026-12-08 13:05 UTC

```
$ python3 agent/scout.py
screened=40 pass=0 watch=3 drop=37
brief -> output/brief.md
```

- 40 fresh pools fetched (both pages served **live**), 40 mints
  verified on-chain.
- 37 dropped — 36 failed the $10,000 liquidity floor within minutes
  of launch; 1 failed the 25-transactions floor.
- Watch list: ROOJNG/SOL 47.8 (liquidity $78.4k), CASH/SOL 42.9
  ($21.6k), SPACEDOG/SOL 35.8 ($12.7k) — all with mint + freeze
  authorities renounced, read from the mint accounts.
- Zero passed the full bar (≥55) in this run. The agent reports that
  plainly rather than inflating results — the honesty is the product.

## Demo video — already produced (no phone recording needed)

`demo.mp4` · 2:09 · 1280×720 · narrated walkthrough built from the
real 2026-12-08 live run (genuine terminal output and brief figures,
no mock data). Shot list:

| # | Time | Visual | Narration gist |
|---|------|--------|----------------|
| 1 | 0:00–0:21 | Title + the problem | Thousands of new pools daily; almost all dust/dead/rugs; manual checking is impossible |
| 2 | 0:21–0:41 | How it works | CoinGecko new-pool feed → hard rules (liquidity / activity floors), reasons written down |
| 3 | 0:41–1:05 | Solana ground truth | Mint + freeze authority read from the mint account; 20 of 100 points; "renounced" only when read on-chain |
| 4 | 1:05–1:20 | Terminal, real run | One command; 40 pools fetched, 40 mints verified, all screened |
| 5 | 1:20–1:48 | Results board | 40 screened · 0 pass · 3 watch · 37 dropped; watch-list table with scores |
| 6 | 1:48–2:09 | Closing | CoinGecko screens, Solana verifies, every figure traceable; repo link; not financial advice |

Full narration text is reproduced in the project working notes; the
video file itself is the deliverable.

## Remaining steps (account holder only)

1. Upload `demo.mp4` to YouTube/Loom → get the video URL.
2. Push the final package to GitHub (files changed since the last
   push: `README.md`, `agent/scout.py`, `output/brief.md`,
   `output/brief.json`; new: `SUBMISSION.md`, `demo.mp4`).
3. Submit on Superteam Earn before **15 Dec 2026, 23:59 UTC** using
   the answers above, from the holder's Earn account.
