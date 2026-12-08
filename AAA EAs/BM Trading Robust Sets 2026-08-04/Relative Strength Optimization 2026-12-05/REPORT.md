# Relative Strength optimisation - NO IMPROVEMENT, keep raw MAIN (2026-12-05)

Owner: "do both" (part 2: full pipeline on Relative Strength). PLAN.md frozen before any search. Raw study: `Relative Strength Raw 2026-12-05/`.
USTEC traded, US500 reference. Split (data_split, end 2026-11-28): dev 2019-07-16 -> 2023-11-28, validation -> 2024-11-28, OOS -> 2026-11-28
(retrospective, previously inspected). R = 1% risk to the stop.

## Engine parity (PARITY.json) - exact
numba M1 replay (`engine.py`), commission 0.625 price units / lot, no extra fill cost needed.
MAIN 990 / 990 trades same day + direction, R 86.2 vs native 86.1, per-trade corr 1.00; Z15 868 / 868, 87.3 vs 87.1R; NOBETA 967 / 967, 68.2 vs 67.6R.
Z vs the EA's RS_TABLE log: 1,778 days, mean |diff| 0.0002.

## Search (SEARCH_RESULTS.json): 191 configurations + 30 plateau neighbours = 221
Stages: check time, Z + beta, lookback, stop, stop management, target, session / re-check, direction, filters, max trades.
Leaders: check 10:00 (raw), Z 2.5 (raw 1.25), lookback 20, stop 0.3 x avg range (raw 0.6), breakeven at +1R, no target or 3R (raw 1.67R), flat 15:58.
Session, direction, filters and max trades never beat that. F1 and F2 are the same ledger (max 2 trades has no effect without re-checks).

| Version | Window | Trades | /month | /day | R | PF | Win % | DD R | R/DD |
|---|---|---|---|---|---|---|---|---|---|
| RAW MAIN | dev | 541 | 10.3 | 0.49 | +34.8 | 1.19 | 53.4 | 12.9 | 2.71 |
| F1 (Z2.5, stop 0.3, BE 1R, no target) | dev | 253 | 4.8 | 0.23 | +58.3 | 1.54 | 32.4 | 9.9 | 5.86 |
| F3 (same, 3R target) | dev | 253 | 4.8 | 0.23 | +57.6 | 1.54 | 33.6 | 8.3 | 6.95 |
| RAW MAIN | validation | 143 | 11.9 | 0.57 | +18.0 | 1.38 | 50.3 | 4.5 | **4.01** |
| F1 | validation | 69 | 5.7 | 0.27 | +23.3 | 1.89 | 30.4 | 6.1 | 3.84 |
| F3 | validation | 69 | 5.7 | 0.27 | +21.9 | 1.84 | 31.9 | 6.1 | 3.62 |

- Plateau: all finalists PASS (13-14 neighbours, 100% profitable, median PF 1.37-1.40).
- Validation: finalists are positive with PF >= 1.10, but their R/DD (3.84) does NOT beat raw MAIN (4.01) -> **NO_IMPROVEMENT_AT_VALIDATION**.
- Walk-forward (3y train / 1y test inside 2019-07 -> 2024-11, plateau pick, 2,000 blind runs): chained 131 trades +11.4R, 2/3 folds positive (fold 1 pick lost -4.8R; the last fold had only 14 trades),
  p 0.92 -> **FAIL** (the training-best settings do not beat random picks out of sample).

## Diagnostic only, after the decision (DIAG.json)
| Version | Window | Trades | /month | /day | R | PF | Win % | DD R |
|---|---|---|---|---|---|---|---|---|
| RAW MAIN | OOS 2024-11 -> 2026-11 | 306 | 12.8 | 0.61 | +33.5 | 1.36 | 51.3 | 8.0 |
| F1 | OOS | 151 | 6.3 | 0.30 | +18.1 | 1.26 | 33.1 | 7.8 |
| RAW MAIN | all 2019-07 -> 2026-11 | 990 | 11.2 | 0.53 | +86.3 | 1.26 | 52.3 | 12.9 |
| F1 | all | 473 | 5.3 | 0.25 | +99.7 | 1.49 | 32.3 | 9.9 |

F1 by year (R): 2019 -2.7, 2020 +20.0, 2021 +2.7, 2022 +24.4, 2023 +16.1, 2024 +27.7, 2025 +10.1, 2026 +4.1.
RAW by year: -2.5, +14.0, +8.5, +19.8, +0.2, +21.0, +12.6, +18.3. The optimised version's edge sits in 2020-2024 (the search window); in the
last two years it earns about half of raw. Raw MAIN stays. No native confirmation / stage-6 rerun (nothing promoted). Nothing installed or pushed.
