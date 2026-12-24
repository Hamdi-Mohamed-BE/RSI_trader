# FOMC Gold Presser (S4) optimisation 2026-12-22 - NOT QUALIFIED (walk-forward fails); keep the raw rules

PLAN.md frozen first. Dukascopy real ticks, FOMC meetings with a press conference, 2020-01-01 -> 2026-12-05, frozen raw engine helpers.
Parity: new engine with raw settings = raw S4 ledger 50 / 50 trades, +15.21R (PARITY.json). 5,400 configs (SEARCH_RESULTS.json), 1,154 eligible in
development, 969 on a plateau (SELECT.json). Pick = decision 14:40 NY, threshold 4A, stop at the opposite 14:30-14:40 extreme (>= 2A), NO target,
breakeven at +1R, exit 16:00 NY, both sides. The 14:40 decision time had been seen before as a raw-study sensitivity (+22.1R) - disclosed.

| Version | Window | Trades | /month | /day | R | PF | Win % | DD R |
|---|---|---|---|---|---|---|---|---|
| Pick | Dev 2020-23 | 21 | 0.45 | 0.021 | +10.0 | 2.85 | 47.6 | 1.94 |
| Pick | Validation 2024 | 7 | 0.58 | 0.027 | +8.8 | 3.99 | 57.1 | 1.12 |
| Pick | OOS 2024-12 -> 2026-12 | 10 | 0.42 | 0.019 | +4.4 | 3.09 | 60.0 | 2.09 |
| Pick | All 2020-26 | 38 | 0.46 | 0.021 | +23.2 | 3.22 | 52.6 | 2.09 |
| Raw | Dev 2020-23 | 27 | 0.57 | 0.026 | +3.5 | 1.50 | 55.6 | 2.17 |
| Raw | Validation 2024 | 8 | 0.67 | 0.031 | +4.0 | 3.04 | 62.5 | 1.60 |
| Raw | OOS | 15 | 0.63 | 0.029 | +7.7 | 3.37 | 73.3 | 2.03 |
| Raw | All 2020-26 | 50 | 0.60 | 0.028 | +15.2 | 2.24 | 62.0 | 2.17 |

Stage 6: pick MC resample red 0.7% / randomize 0%, random entry p 0.005, 2x cost +20.7R, without 5 best meetings +4.3R, random direction
-11.1 to +3.3R, non-event days 3 trades -1.2R, last 12 m -0.7R (4 trades). Raw: MC 0.7 / 0%, p 0.005, 2x cost +12.7R, without best 5 +6.0R.
Walk-forward (2 folds, min 12 trades per 3 y train): chained 12 trades +2.9R, p 0.153 -> FAIL. The pick won only on 2020-24 (selection years);
on the OOS it made less than raw (+4.4R vs +7.7R). Verdict: NOT QUALIFIED, keep raw S4 (already the FOMC Gold Presser EA). No native run needed.
