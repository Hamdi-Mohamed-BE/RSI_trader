# Larry Williams Nasdaq breakout - stage 5 optimisation (2026-12-23): pick passes validation but FAILS walk-forward and the last 2 years -> keep RAW
PLAN.md (frozen) + Addendum 1 (reverse removed: engine parity failed) + Addendum 2 (ENGINE FILL BUG found by the native check of the first pick: a level already passed at the bar
open filled at the level; first search INVALID, kept in INVALID-fillbug/: its pick showed engine +137.8R vs MT5 +24.3R). Fixed engine parity: raw 1,319 trades +98.6R vs MT5 +96.4R;
pick engine +61.6R vs MT5 +62.4R (746 same days). 2,123 configs; dev 2020-01-01 -> 2023-12-19, validation -> 2024-12-19, OOS -> 2026-12-19.
Pick (best validation R/DD of 3 plateau-passing finalists): k 0.5 x prior RTH range from the 09:30 open, triggers from 09:45, stop 0.5 x range, target 1.5 x range, breakeven after
+0.5 x range, exit 15:59 NY, both sides, only after a narrower-than-median prior day.
| Version (MT5, R after commission, 1R = 1% of price) | Trades (/month, /day) | All R / PF / DD | 2020-23 | 2024 check | Last 2 y | Last 12 m (engine) |
|---|---|---|---|---|---|---|
| Raw | 1,320 (15.8, 0.73) | +95.8 / 1.25 / 18.2 | +56.5 | -3.2 | +42.6 | +19.5 |
| Optimised pick | 751 (9.0, 0.41) | +62.4 / 1.42 / ~10.8 | +55.1 | +7.7 | -0.4 | -4.9 |
Years (engine, pick): 2020 +13.7, 2021 +13.4, 2022 +21.0, 2023 +5.6, 2024 +8.8, 2025 +2.8, 2026 -3.7. Walk-forward FAIL (p 0.51, chained +5.2R, 1 of 2 folds positive).
MC 0% red, 2x cost +55R, without best 10 days +38.9R. Verdict: validation passed by the frozen rule, but the walk-forward fails and the edge fades after 2023 -> NOT QUALIFIED;
the raw rule (YELLOW) stays. Nothing installed or pushed.
