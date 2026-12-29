# Nasdaq Two Down Days - optimisation result (2026-12-28): NO_IMPROVEMENT_AT_VALIDATION, keep raw
PLAN.md + Addendum 1 frozen before results. Engine parity vs native raw: 202 / 203 trades (missing one 2026-12-22 entry at the data end), +65.4R vs +66.8R (PARITY_v2.json); v1 / v2 engines identical on old settings.
96,228 settings (decision time 15:00 / 15:30 / 15:55 NY, 1-3 down days, close-to-close or red day, minimum drop, hold 1-7 days, exit at first up close, SMA200 / SMA50 trend,
ATR stop 3 / 5, ATR target 2 / 4, ATR trailing 2 / 3, weekend flat). Dev 2020-01-02 -> 2023-12-24, validation -> 2024-12-24, OOS -> 2026-12-24.

| | dev | validation | OOS (shown after the decision) | all |
|---|---|---|---|---|
| RAW (2 down closes, hold 3 days) | 116 tr +22.3R PF 1.19 DD 30.4R | 28 tr +15.5R PF 2.23 DD 5.7R | 58 tr +27.6R PF 1.59 | 202 tr +65.4R PF 1.37 DD 30.4R |
| Finalist (+ exit at first up close, close > SMA50, weekend flat; plateau 100%) | 64 tr +42.6R PF 3.83 DD 2.5R | 21 tr +8.4R PF 2.09 R/DD 2.59 (raw 2.75) -> FAIL | 24 tr -3.6R PF 0.80 | 109 tr +47.4R PF 2.18 DD 6.9R |

The three finalists are the same trades (hold 3/4/5 days and the 4 ATR target never bind once the first up close exits). Walk-forward PASS (p 0.01, chained +14.4R over 26 trades) but the
validation rule fails and the finalist loses in OOS. Keep raw. Post-hoc lead only (not qualified, picked after seeing all windows): RAW + "exit at the first up close" (max 3 days):
203 trades +83.7R PF 1.75 DD 9.2R (dev +40.5 / val +9.9 / OOS +33.3R). Files: SEARCH.json, SELECT.json, engine.py, select via GBPJPY folder select_pick.py.
