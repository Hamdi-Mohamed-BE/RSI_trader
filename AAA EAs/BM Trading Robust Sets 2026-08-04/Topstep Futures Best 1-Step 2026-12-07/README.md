# Best 1-Step bots on Topstep futures accounts (2026-12-07)

Owner: "simulate what we have against future prop accounts ... like Topstep and follow the same rules". Research only: a Python replay of
frozen ledgers; nothing was built, installed or traded. Method, rules and assumptions are in the `sim.py` docstring; results are in `RESULTS.json`.

## Method
- **Signals:** Best 1-Step as built (INPUTS-NEWNF, native MT5 CFD ledgers 2021-10-07 -> 2026-10-06, 5-minute marks).
- **Instruments:** USTEC -> MNQ, gold -> MGC, USDJPY -> 6J. UK100 was dropped (no FTSE future at Topstep).
- **Forced flat:** everything is closed at 15:10 CT, at the last 5-minute mark. Forced flat hit:
  - Nasdaq 5M: 503 of 1,285 trades
  - EMA3: 189 of 207
  - 3WG: 166 of 278
  - Asia Breakout: 97 of 189
- **Contracts:** rounded down; 1 contract allowed when it risks <= 1.5x the budget, otherwise the trade is skipped. Max position cap applies.
- **Costs:** futures commissions as assumed ($1.50 / $2.00 / $5.00 round turn). STRESS adds 1 tick of slippage per side.

## Rules
- Topstep help center, read 2026-12-07. The Combine and XFA rules are official.
- Scaling-plan tiers are an image on the help page, so the XFA cap was fixed at the start tier: 2 / 3 / 3 minis (assumed).
- Not modelled: subscription, reset and activation fees.

## Combine (every weekday start, within 120 trading days, no daily loss limit; adding the optional daily loss limit changed almost nothing)
| Account | Risk / trade | Trades/month | Trades/day | Pass <= 20 / 60 / 120 d | Fail | Median d | 2021-23 | 2023-24 | last 2 y | stress <= 120 |
|---|---|---|---|---|---|---|---|---|---|---|
| 50K | $150 | 36.9 | 1.70 | 3 / 38 / 73% | 14% | 59 | 70% | 62% | 83% | 68% |
| 50K | $200 | 47.2 | 2.17 | 15 / 61 / 81% | 19% | 40 | 60% | 90% | 100% | 72% |
| 50K | $300 | 58.5 | 2.69 | 29 / 60 / 62% | 38% | 22 | 47% | 69% | 74% | 58% |
| 100K | $300 | 58.5 | 2.69 | 7 / 55 / 80% | 20% | 49 | 60% | 100% | 90% | 74% |
| 100K | $450 | 64.0 | 2.95 | 20 / 55 / 59% | 41% | 26 | 45% | 56% | 76% | 56% |
| 150K | $300 | 58.5 | 2.69 | 1 / 30 / 76% | 0.2% | 70 | 54% | 100% | 87% | 70% |
| 150K | $450 | 64.0 | 2.95 | 7 / 56 / 79% | 21% | 47 | 62% | 96% | 88% | 73% |

## Express Funded, 12 months, trader's 90% share
Payout policy "max" takes 50% (up to the cap) as soon as allowed. Because the MLL then moves to $0, almost every account is lost:
- 97-100% are breached;
- the median account pays about $700-1,400 in total.

Policy "keep" never takes the balance below one MLL of cushion.
| Account | Risk / trade | Path | Breach | Any payout | Median paid | Mean paid | Last 2 y mean | 2021-23 mean | Stress mean (breach) |
|---|---|---|---|---|---|---|---|---|---|
| 50K | $200 | Standard, keep | 37% | 79% | $11.3k | $9.2k | $13.2k | $5.0k | $6.4k (60%) |
| 50K | $200 | Consistency, keep | 32% | 78% | $8.4k | $7.3k | $11.4k | $3.6k | $5.6k (43%) |
| 100K | $200 | Standard, keep | 21% | 92% | $11.6k | $10.1k | $13.3k | $6.3k | $9.1k (22%) |
| 100K | $300 | Standard, keep | 57% | 79% | $15.8k | $13.4k | $16.4k | $7.9k | $12.0k (55%) |
| 150K | $300 | Standard, keep | 0.3% | 99.7% | $18.3k | $16.7k | $22.5k | $11.1k | $14.5k (14%) |
| 150K | $450 | Standard, keep | 52% | 80% | $25.1k | $20.8k | $29.0k | $12.4k | $15.6k (71%) |

## Biggest earners (50K $200, net, 5 years)
- Overnight Bias ORB: $15.9k
- Nasdaq 5M (day-flat): $15.7k
- USDJPY London: $14.1k (only 177 of 461 trades fit: 6J is a large contract)
- Twin Morning Momentum: $13.0k

The gold multi-day EAs (EMA3, 3WG) add little once they are forced flat each day.

## Caveats
- In-sample: same history as the EA selection.
- CFD prices stand in for futures (different basis, spread and fills).
- No re-entry after a forced flat.
- Contract granularity on micros causes skipped trades (916 at 50K $200).
- Fees not included.
- Our EAs are MT5; Topstep is futures-only (TopstepX / NinjaTrader / Tradovate / Quantower):
  - every bot needs a port (only Nasdaq 5M has a Quantower port, not order-tested);
  - one netted position per contract needs per-bot virtual positions.
- Topstep forbids exploiting SIM fills / tight brackets; automated trading is allowed "with conditions".
