# Nasdaq IBS (tighter "Riptide") optimisation — NOT QUALIFIED (walk-forward FAIL, OOS random-entry FAIL)

PLAN.md frozen before any result. USTEC (Exness CFD), 1x notional, long only. Engine parity exact (PARITY.json: MAIN / T10 / T30 100% same entry days,
R 85.6 / 111.9 / 105.3 vs native 85.7 / 111.9 / 105.3). 122 configurations (SEARCH_RESULTS.json). EA v1.10 defaults = v1.00 T10, 130/130 identical (EA_PARITY.json).
Pick native Model 4 = engine 89/89 trades, 84.1 vs 84.2 R. Headless runs. "R" = % of balance per trade.

## Pick (FINAL.json)
Decision 15:55 NY; day range = full CFD day from 18:00 NY the evening before (not 09:30); buy when price <= 5% of that range; sell when >= 90% of the range
OR at the first decision where the bid is above the entry price; no new entries on Fridays. No stop, no max hold, no trend / extra filter (all tested, none better).
Raw T10 = 09:30 range, 10% / 90%, no profit exit, all weekdays.

## Results (native, $100k)
| Window | Trades | /month | /day | Return | PF | Win | Closed DD (R) | T10 raw (R, PF, trades) | Buy & hold |
|---|---|---|---|---|---|---|---|---|---|
| Dev 2019-07 -> 2023-11 | 69 | 1.32 | 0.061 | +74.3R | 5.48 | 85.5% | 5.6 | +102.5, 3.63, 92 | -22.7% |
| Validation 2023-11 -> 2024-11 | 7 | 0.58 | 0.027 | +5.5R | 3.61 | 71.4% | 2.1 | +1.5, 1.20, 12 | +15.9% |
| OOS 2024-11 -> 2026-11 (previously inspected) | 13 | 0.54 | 0.025 | +4.3R | 1.68 | 76.9% | 3.3 | +7.8, 1.35, 26 | +6.8% |
| All (native compounding) | 89 | 1.01 | 0.046 | +127.9% | 4.37 | 83.1% | 5.6 | +193.4%, 2.63, 130 | +26.9% (DD 75%) |

Equity DD (relative) 11.8% vs T10 14.4% / MAIN 26.6%. Swap -$16.4k. Years (R): 2019 +1.6, 2020 +21.0, 2021 +8.4, 2022 +30.4, 2023 +10.9, 2024 +8.5, 2025 +2.3, 2026 +1.1.
Standard windows: 6m +2.7% (1 trade), 1y +2.8% PF 1.87 (6), 3y +10.0% PF 2.17 (20), 5y +69.6% PF 3.66 (58); equity DD 0.7 / 7.7 / 7.7 / 11.8%.

## Gates
| Gate | Result |
|---|---|
| Plateau (3 finalists) | PASS 100% neighbours profitable, median PF 3.5-4.1 |
| Validation | PASS +5.5R PF 3.61 (7 trades) |
| OOS once | PASS +4.3R PF 1.68 (13 trades) |
| Walk-forward (3y / 1y, 2,000 blind) | **FAIL** p 0.50: chained +19.6R, 3/3 folds positive, but random config choice does as well (almost every config is profitable) |
| Random-entry control (200 copies) | dev p 0.00, val 0.06, **OOS p 0.35 FAIL** (random 15:55 longs earn +0.20R each; pick +0.33R) |
| Three-way MC | full resample 0% / randomize 0%; one-year 3.7% / 4.0% |
| Cost stress | 2x +73.6R, 3x +63.0R |
| Best-day dependence | PASS |
| Deflated Sharpe (122 configs) | 99.2% (annualised 1.64) |

Verdict: NOT QUALIFIED. The optimisation mostly trades fewer, deeper dips (win 83%) and the edge over random Nasdaq longs fades after 2023
(2024-26: 0.5 trades/month, +12R in 3 years). Only 20 trades in the last 3 years: too few to confirm. Nothing installed, deployed or pushed.
