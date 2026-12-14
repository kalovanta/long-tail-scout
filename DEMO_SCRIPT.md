# Long-Tail Scout — demo script (≤3 minutes)

**Published demo:** https://www.youtube.com/watch?v=2MAxJBqEASE
(Unlisted, 2:09, narrated; local source `demo.mp4`, not committed.)
**Screenshot asset:** `docs/brief-screenshot.svg` (PNG render kept locally).

| Time | Visual | Narration |
|---|---|---|
| 0:00–0:20 | Title, then a flood of new Solana pools | “Thousands of new Solana pools appear every day. Most are dust, dead on arrival, or rugs in waiting. No human can vet them all — so Long-Tail Scout does the first pass.” |
| 0:20–0:45 | Terminal: `python3 agent/scout.py` | “One command starts the agent. CoinGecko's onchain new-pools feed is the wide net. With the Analyst key, the Pro megafilter adds young pools that already clear liquidity and activity floors.” |
| 0:45–1:10 | Rules/score overlay | “Hard floors drop untradeable pools. Survivors are scored out of 100: liquidity, activity, buy pressure, age, renounced authorities, and top-holder concentration from CoinGecko Pro.” |
| 1:10–1:35 | Mint account / authority lines in the brief | “Market data is not enough. For every candidate, the agent reads the SPL mint directly through Solana RPC. If mint or freeze authority is still live, the brief says so — it never claims ‘renounced’ without reading it on-chain.” |
| 1:35–2:00 | `output/brief.md` PASS/WATCH sections | “The 14 December live run screened 56 deduped pools: 3 pass, 20 watch, 33 dropped. Every figure names its source, and the JSON brief keeps the full reason trail.” |
| 2:00–2:25 | Survival section | “The agent also remembers earlier PASS and WATCH pools and re-checks them. Some survived with more liquidity; others had their liquidity gone. That turns a one-off screen into a track record.” |
| 2:25–2:50 | Repo README + screenshot | “It is Python standard library only — clone, optionally add your own CoinGecko key in `.env`, and run. CoinGecko screens, Solana verifies, and every number is traceable. Not financial advice.” |

## Capture notes

- The published 2:09 video already covers this flow with a real run.
- For a re-record, capture the terminal command, the PASS section, and the
  survival section from `output/brief.md`; do not show `.env` or any key.
- Remaining account-holder step: submit on Superteam Earn before
  15 Dec 2026, 23:59 UTC (16 Dec 06:59 WIB).
