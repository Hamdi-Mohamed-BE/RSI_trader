# Ava Nasdaq bots on real NQ futures -> Topstep 50K (2026-12-07)

Owner requests (2026-12-07), in order:
- "go ahead with the Nasdaq bots on Ava, raw results and best risk management on prop firms like Topstep, pass rate, median days, breach rate, expected payouts per BOT".
- "restart only nasdaq bots, redo all from 0".
- "just use 1 micro contract or 1 contract".
- "use 50k account".
- "use MNQ".

Research only. Nothing installed, no live terminal touched, nothing pushed.

## Data and method
- **Prices.** Ava demo CME continuous E-mini Nasdaq-100 `ENQc1` (real futures prices, not a CFD). Contract: $20/pt, tick 0.25, minimum 1 contract.
- **Terminal.** Isolated tester copy `_Backtests/MT5-Ava-Futures-20260909` only. The live Ava terminal was not used. Reading Ava's specs and bars with the Python MetaTrader5 API was read-only (`export.py`).
- **Server clock = UTC.**
  - Cash-open volume spike at 13:30 UTC in summer and 14:30 UTC in December.
  - The live tick time equalled UTC.
  - So the EAs run unchanged with offset 0. Check: Nasdaq 5M entries at 13:35 UTC in summer = 09:35 NY.
- **Native runs.** MT5 Model 1 (1-minute OHLC), 2021-03-01 -> 2026-12-05, $50,000 test account, 150 ms, FIXED 1 contract per trade.
  - Model 4 was not used: real NQ ticks are about 300 MB per month (about 20 GB for 5 years) vs 12.8 GB free.
  - Coverage: 19-23 Nasdaq 5M trades in every month from 2021-03 to 2026-12, so no data gap.
- **MNQ results.** Ava has no micro history, so 1 MNQ = NQ points x $2, minus $1.50 commission round trip (stress: +$1.00).
- **EAs.** The Best 1-Step package wrappers refuse a netting account ("account is not hedging"; Ava is netting). The runs therefore use the underlying strategy EAs with the package inputs (`study.py`):
  - production Nasdaq 5M REPLACE (2488443f62a8);
  - ONB (Video Ideas Raw, strategy 4);
  - Morning Momentum (Twin Continuation, InpSwing=false);
  - Selective V3 (US100 Selective ORB Research EA).
- **Research-copy change** (`EA/Ava Tick *.mq5`, `BUILD.json`). One header in each copy:
  - every order price, SL and TP is rounded to the 0.25 tick (futures reject other prices: "invalid stops");
  - an opening order is sent at the broker minimum (1 contract);
  - a trailing modify that changes nothing after rounding is skipped.
  - The remaining journal rejections are "market closed" trail modifies during the CME break / weekend. They do not change any trade.
- **Topstep compliance.** Nasdaq 5M normally holds overnight, so a FLAT version closes at 15:55 NY = 14:55 CT.
  - A first try at 16:05 NY failed: Ava's ENQc1 trading ends at 21:00 UTC. Kept in `native-INVALID-flat1605/`.
  - ONB (flat 15:30 NY), MOM (out 14:50 CT) and Selective V3 (flat 15:55 NY) are already flat in time.
- **Topstep rules** = `Topstep Futures Best 1-Step 2026-12-07/sim.py` (help.topstep.com, read 2026-12-07), Combine 50K:
  - $3,000 target;
  - $2,000 end-of-day trailing MLL; an intraday touch fails the account;
  - best day < 55% of the target;
  - minimum 2 days; flat 15:10 CT.
- **Topstep XFA** (funded account):
  - MLL locks at $0 after the first payout;
  - Standard payout: 5 days of $150+, 50% of balance, cap $2,000;
  - Consistency path: cap $3,000;
  - 90% split;
  - assumed cap 2 minis = 20 MNQ.
- **Intraday equity marks.** Every 5 minutes, from the adverse 1-minute extreme of the USTEC CFD bars (moves only; CFD data ends 2026-11-27).
- **Combined bots.** One MNQ position direction at a time (Topstep nets per contract), so a trade opposite to an open one is skipped.
- **Starts.** Every weekday 2021-03 -> 2026-11. Combine horizon 120 trading days, XFA horizon 250.
- **Not included.** Fees (monthly Combine fee, activation fee), Topstep scaling-plan details, the news / automation conditions, the continuous-contract roll for the hold version.
- **Bias.** In-sample. The OOS window (last 2 years) had been viewed before on CFDs.

## 1. Raw results, 1 MNQ per trade (2021-03 -> 2026-12, $ per 1 MNQ after $1.50 commission)
| Bot | Trades | /month | /day | Net $ | $/month | PF | Win % | Closed DD $ | Median stop | Worst trade $ |
|---|---|---|---|---|---|---|---|---|---|---|
| Nasdaq 5M DI OFF (holds overnight, as installed) | 1,477 | 21.4 | 1.02 | 50,776 | 734 | 1.27 | 47.3 | 4,492 | 118 pt ($236) | -1,220 |
| Nasdaq 5M DI ON (holds) | 1,132 | 16.4 | 0.78 | 51,458 | 744 | 1.37 | 48.5 | 4,296 | 116 pt ($231) | -1,220 |
| Nasdaq 5M DI OFF, flat 14:55 CT | 1,477 | 21.4 | 1.02 | 44,721 | 647 | 1.28 | 47.9 | 4,930 | 118 pt | -1,220 |
| **Nasdaq 5M DI ON, flat 14:55 CT** | 1,132 | 16.4 | 0.78 | 47,193 | 682 | 1.40 | 49.2 | 3,384 | 116 pt | -1,220 |
| **Overnight Bias ORB** | 614 | 8.9 | 0.42 | 22,636 | 327 | 1.50 | 50.8 | 1,532 | 85 pt ($170) | -560 |
| **Morning Momentum** | 198 | 2.9 | 0.14 | 17,009 | 246 | 2.32 | 52.5 | 909 | 75 pt ($150) | -152 |
| US100 Selective ORB V3 | 53 | 0.8 | 0.04 | 2,970 | 43 | 2.44 | 83.0 | 924 | 114 pt | -374 |

Per window ($ per MNQ / PF):

| Bot | dev 2021-03 -> 2023-12 | val -> 2024-12 | OOS -> 2026-12 |
|---|---|---|---|
| Nasdaq 5M DI ON flat | +14,060 / 1.28 | +4,829 / 1.27 | +28,304 / 1.56 |
| Nasdaq 5M DI OFF flat | +11,481 / 1.17 | +4,253 / 1.18 | +28,987 / 1.43 |
| ONB | +7,994 / 1.40 | +4,726 / 1.69 | +9,916 / 1.54 |
| MOM | +8,840 / 2.52 | +807 / 1.34 | +7,362 / 2.58 |

- Every year 2021-2026 is positive for all three main bots. The weakest year was 2023: Nasdaq ON +$2.6k, ONB +$1.0k, MOM +$0.8k.
- Selective V3 barely trades on futures (its volume filters); not usable.
- The real-futures results agree with the CFD studies: Nasdaq 5M DI ON beats DI OFF; ONB and MOM are the cleanest edges.

## 2. Topstep 50K per bot (Combine pass / fail within 120 trading days, history starts; XFA = 12-month funded payouts to you, after 90%)
"keep" = never withdraw below $2,000 of cushion (the MLL is $0 after the first payout). The max-payout policy breaches 85-100% of XFA accounts for every bot, so keep is the right policy.

| Bot / sizing | Pass <=20 d | <=60 d | <=120 d | Fail | Median days to pass | XFA breach (keep) | XFA payouts 12 m mean / median | Stress pass <=120 d |
|---|---|---|---|---|---|---|---|---|
| Nasdaq 5M DI ON, 1 MNQ | 3.7% | 32.7% | 56.1% | 27.1% | 51 | 73% | $2,991 / $1,418 | 55.7% |
| Nasdaq 5M DI ON, 2 MNQ | 19.3% | 35.3% | 36.1% | 63.7% | 20 | 98% | $1,751 / $0 | 35.2% |
| Nasdaq 5M DI OFF, 1 MNQ | 4.2% | 29.7% | 43.5% | 44.3% | 44 | 92% | $1,512 / $145 | 42.6% |
| ONB, 1 MNQ | 0.4% | 5.3% | 30.7% | **0.0%** | 92 | **0%** | $1,531 / $1,223 | 29.1% |
| ONB, 2 MNQ | 4.2% | 26.6% | 44.9% | 27.6% | 55 | 56% | $2,482 / $593 | 42.7% |
| ONB, $400 risk (about 2 MNQ) | 1.7% | 20.9% | 53.8% | 20.3% | 68 | 47% | $3,024 / $2,405 | 52.2% |
| MOM, 2 MNQ | 0.3% | 9.2% | 33.4% | **0.0%** | 81 | **0%** | $1,776 / $1,206 | 33.4% |
| MOM, 3 MNQ | 1.3% | 20.4% | 48.7% | 18.5% | 72 | 44% | $2,309 / $1,648 | 48.6% |
| Selective V3, any size | <=2% | <=20% | <=41% | up to 37% | - | - | <= $900 | - |

The rest of the 120 days = still open: no pass and no fail yet (Topstep has no time limit, only the monthly fee).

## 3. Combined (one account, all on MNQ)
| Combination / sizing | Trades/month | Pass <=20 d | <=60 d | <=120 d | Fail | Median d | XFA breach (keep) | XFA 12 m mean / median | dev / val / OOS pass <=120 d |
|---|---|---|---|---|---|---|---|---|---|
| **ONB + MOM, $300 risk per trade** | 11.2 | 3.2% | 36.4% | **71.9%** | 20.3% | 60 | 44% | $4,394 / $3,766 | 81 / 84 / 52% |
| ONB + MOM, 2 MNQ each | 11.4 | 6.2% | 40.1% | 65.1% | 29.4% | 50 | 58% | $5,035 / $3,585 | 73 / 84 / 43% |
| ONB + MOM, 1 MNQ each | 11.4 | 0.7% | 19.2% | 49.0% | 3.5% | 70 | 13% | $3,003 / $2,564 | - |
| Nasdaq DI ON + ONB + MOM, 1 MNQ each | 26.1 | 12.8% | 52.2% | 64.9% | 33.3% | 36 | 72% | $5,582 / $2,249 | 56 / 76 / 73% |
| All 4 (DI ON), 1 MNQ each | 26.6 | 12.8% | 53.1% | 65.5% | 32.7% | 36 | 76% | $5,622 / $2,636 | 56 / 76 / 74% |
| All 4 (DI OFF), 1 MNQ each | 30.4 | 14.1% | 41.5% | 49.2% | 48.5% | 31 | 95% | $2,569 / $262 | 45 / 62 / 48% |

- The daily loss limit (DLL $1,000, soft) changed nothing: same pass and fail rates.
- Bigger fixed size (3-10 MNQ) always fails more (fail 64-85%). Nasdaq 5M's stop is about $230 per MNQ and its worst trade -$1,220 per MNQ, against a $2,000 MLL.

## Best risk management (in-sample)
- **Fastest / best pass rate.** ONB + MOM at about $300 risk per trade:
  - 72% pass within 120 trading days, median 60 days, 20% fail;
  - XFA with a $2,000 cushion kept: about $4.4k paid in the first 12 months (median $3.8k), 44% breach.
  - It is weaker in the last 2 years (52% pass).
- **Safest.** ONB 1 MNQ or MOM 2 MNQ: 0% fail and 0% XFA breach, but slow (median 81-92 days, only 31-33% pass within 120 days). Payouts are about $1.5-1.8k a year.
- **Nasdaq 5M on Topstep:** DI ON, flat by 14:55 CT, 1 MNQ only (56% pass, 27% fail, median 51 d). Adding it to ONB + MOM speeds passing (median 36 d, 53% within 60 d) but raises fails to 33% and XFA breaches to 72%. Never 2+ MNQ.
- Always use the keep-cushion payout policy, never the maximum payout.
- Expected cost: about $3k profit needs roughly 2-3 monthly fees on average at the 120-day pace (fees not modelled).

## Files
- `export.py` / `SPEC.json`: read-only ENQc1 spec and clock check.
- `study.py`: build / native runs; `BUILD.json`.
- `native/`: the 7 cases (journals, trades, reports); `native-INVALID-flat1605/`.
- `topstep.py` -> `TOPSTEP.json`: raw windows and Topstep 50K grid per bot and combination.
