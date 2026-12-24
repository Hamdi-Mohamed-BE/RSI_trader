# DAX 5 a.m. box breakout - stage 5 optimisation (2026-12-23): NO_IMPROVEMENT_AT_VALIDATION -> keep RAW
PLAN.md (frozen) + Addendum 1 (bar spread scale fixed before the search; parity raw engine 262 trades +24.2R vs MT5 +23.7R, 262 same days). 2,127 configs (60 one-step + 2,048 grid),
dev 2020-01-01 -> 2023-12-19. All 3 finalists use a 5 x ATR stop + 2 x ATR trail after +1R + exit 17:30 (finalist 3 also a 09:30-10:00 box, EMA20). Plateau 100% for all.
Validation 2024 R/DD: finalists 3.22 / 3.18 / 2.02 vs raw 3.51 -> no pick (rule). MT5 confirmation of finalists 1 / 2 (diagnostic, OOS looked at after the decision):
| Version (MT5, R after costs) | Trades (/month, /day) | All R / PF / DD | 2020-23 (search) | 2024 check | Last 2 y | Last 12 m | Equity DD | w/o best 5 days |
|---|---|---|---|---|---|---|---|---|
| Raw | 262 (3.13, 0.14) | +23.7 / 1.64 / 2.6 | +8.1 | +4.8 (DD 1.4) | +10.8 (DD 1.6) | +6.9 | 2.9% | +16.4 |
| F1: EMA10, 5 ATR stop, 2 ATR trail after +1R, exit 17:30 | 261 (3.12, 0.14) | +38.0 / 1.79 / 4.4 | +18.4 | +6.6 (DD 2.0) | +13.0 (DD 4.4) | +6.7 | 3.6% | +29.0 |
| F2: F1 + 1.5R target | 261 (3.12, 0.14) | +38.8 / 1.80 / 4.4 | +18.2 | +6.5 (DD 2.0) | +14.1 (DD 4.4) | +7.0 | 3.6% | +31.3 |
Years F1: 2020 +6.3, 2021 +1.1, 2022 +10.2, 2023 +0.8, 2024 +6.6, 2025 +6.6, 2026 +6.4 (raw +0.8, +0.1, +6.4, +0.8, +4.8, +4.0, +6.8). MC 0 / 0% red, 2x cost +37R.
Most of F1's extra R is in the search years (2020-23: +10.3R); on unseen data it adds +4.0R over 3 years with 2-3x the drawdown; last 12 months equal. Keep raw. Nothing installed or pushed.
