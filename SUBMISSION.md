# Long Tail Scout — Superteam Earn submission (DRAFT)

**Track:** Long Tail: AI Agents with CoinGecko Data (Superteam Earn × CoinGecko)
**Deadline:** 15 Dec 2026, 23:59 UTC (16 Dec 06:59 WIB)
**Status:** package ready; NOT yet submitted — final submit needs the
account holder's Earn sign-in.

## Links for the submission form

- **Live link:** https://github.com/kalovanta/long-tail-scout
  The project is a runnable agent (Python 3.11+, stdlib only), not a
  hosted web app: the repo *is* the live artifact. It contains the full
  source, a bundled offline snapshot, a screenshot of a real brief, and
  `output/brief.md` / `output/brief.json` produced by a real live run
  on 2026-12-14 (03:35 UTC). A judge can clone it and reproduce a run
  from the README in under a minute.
- **GitHub repo:** https://github.com/kalovanta/long-tail-scout (public)
- **Demo video:** https://www.youtube.com/watch?v=2MAxJBqEASE
  (Unlisted, 2 min 09 s, narrated — uploaded 2026-12-08 to the
  holder's channel "Haise Vnz". Local file: `demo.mp4`.)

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

CoinGecko data is the agent's only market data source and drives every
screening decision:

- `GET /networks/solana/new_pools` (GeckoTerminal onchain) supplies the
  wide net: price, liquidity (`reserve_in_usd`), 24h volume, buy/sell
  transaction counts, FDV, pool creation time, DEX, and base-token mint.
- With the hackathon's complimentary Analyst key, `GET
  /onchain/pools/megafilter` on the Pro host adds young Solana pools
  that already clear liquidity/activity floors server-side; results are
  merged and deduped with the new-pools feed.
- `GET /onchain/networks/solana/tokens/{address}/top_holders` feeds
  top-1/top-10 holder concentration into the score (20 of 100 points).
  When CoinGecko has no holder data yet for a minutes-old token, the
  brief says so and awards no points rather than inventing a number.
- Pool-by-address re-checks power survival tracking: earlier PASS/WATCH
  pools are revisited on later runs and reported as survived, weakened,
  or liquidity gone.
- Hard rules and the 0–100 score are computed only from these fields
  plus the on-chain authority check below. Every brief attributes its
  data to CoinGecko and records, per endpoint, whether data was served
  live or from cache. The API key lives only in a gitignored `.env`.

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

## Evidence — live run, 2026-12-14 03:35 UTC

```
$ python3 agent/scout.py
screened=56 pass=3 watch=20 drop=33
brief -> output/brief.md
survival_rechecked=8
```

- 56 deduped pools: 37 from the public new-pools feed plus 19 added by
  the Analyst/Pro megafilter; all 34 recorded sources served live.
- PASS: WEIGHTS/SOL 60.8 (liquidity $97.9k, 2,503 tx), NBR/SOL 59.2
  ($90.1k, 2,500 tx), WEIGHTS/SOL 58.0 ($70.3k, 2,088 tx) — mint and
  freeze authorities renounced, read from the mint accounts.
- Survival re-checks of 8 earlier pools: SPACEDOG/SOL survived
  ($12.7k on 8 Dec → $20.1k), while ROOJNG/SOL ($78.4k → ~$0) and
  CASH/SOL ($21.6k → ~$0) had their liquidity gone — exactly the
  long-tail risk this agent exists to surface.
- Offline snapshot run also verified the same day (20 screened,
  0 pass, 2 watch, 18 dropped).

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

## Remaining steps

1. ~~Upload `demo.mp4` to YouTube~~ — DONE 2026-12-08:
   https://www.youtube.com/watch?v=2MAxJBqEASE (Unlisted).
2. ~~Push the final package to GitHub~~ — DONE (public repo;
   14 Dec refresh adds Pro megafilter, holder-concentration scoring,
   survival tracking, fresh brief, and screenshot).
3. Submit on Superteam Earn before **15 Dec 2026, 23:59 UTC** using
   the answers above, from the holder's Earn account.
