# Nasdaq 5M profile optimisation (2026-12-15/16) - REJECTED_AT_VALIDATION, keep production

Owner: "run the full optimisation and find the best version" -> "focus to find the best version of 5m nasdaq to use here" (Best 1-Step) ->
"keep the same entry signal" -> "try DI on and off too" -> "be careful of over fitting". Rules: PLAN.md + Addenda 1, 1b, 2 (all written before the stage M results).

## Method
- Research EA = production source (Carry Replace Deployment EA, sha 80aca5f5103f) with a CASES table; weekend flat ON (as the profile installs it).
  Parity vs the production package run (Model 4, 2026-06-08 -> 12-15): 97/97 trades identical (PARITY.json).
- Stage A (320 entry versions) ran and was seen; then cancelled by the owner (entry kept). Stage B stopped before any result. Stage A = diagnostic only.
- Stage M: entry fixed (M5 09:30 bar, EMA12, longs + shorts, REPLACE) x DI14 ON / OFF x 10 stops x 21 trails x 4 targets x session close on/off
  = 3,360 native MT5 Model 1 passes (USTEC, $10k, 1%, 2019-07-16 -> 2026-12-15), parallel optimisation over InpCase. All 3,360 reconciled with the
  optimisation report (money, trade count, no open position) - resume_m.py (the runner was stopped while reading results; no pass re-run).
- Split (data_split.py): dev 2019-07-16 -> 2023-12-15, validation -> 2024-12-15, OOS -> 2026-12-15.

## Result
232 versions met dev PF >= 1.15 / 200 trades / plateau >= 70%. The top 5 per DI setting went to validation: **none beat production in 2024**
(best finalist +7.6R vs production +13.8R; the DI OFF finalists lost money). Walk-forward over the grid FAIL (p 0.55: picking management by the past
3 years did no better than 2,000 blind picks). Decision fixed: keep production. Gates 4-9 were not reached.

Diagnostic AFTER the decision (DIAG.json; OOS was viewed here, so these are not evidence of a better version):

| Version | Trades | /month | /day | Dev R (PF) | 2024 R (PF) | 2025-26 R (PF) | All R | PF | Win | DD R | R/DD |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Production: DI ON, ATR6 stop, ATR6 trail from 1R, hold | 1,469 | 16.5 | 0.76 | +52.7 (1.12) | +13.8 (1.14) | +63.8 (1.37) | +130.3 | 1.18 | 46.6% | 27.5 | 4.74 |
| Production with DI OFF | 1,908 | 21.4 | 0.99 | +40.1 (1.07) | +13.8 (1.11) | +69.9 (1.31) | +123.8 | 1.13 | 45.9% | 28.1 | 4.40 |
| Dev #1: DI ON, ATR3 stop, ATR8 trail from 1R, close 15:55 NY | 1,469 | 16.5 | 0.76 | +133.7 (1.23) | +6.2 (1.05) | +88.0 (1.36) | +227.9 | 1.23 | 32.5% | 32.3 | 7.06 |
| Best DI OFF: same management | 1,908 | 21.4 | 0.99 | +124.2 (1.16) | -2.8 (0.98) | +75.8 (1.23) | +197.2 | 1.15 | 31.4% | 40.0 | 4.93 |
| Smallest change: ATR3 trail from 1R (rest as production) | 1,469 | 16.5 | 0.76 | +64.4 (1.16) | +7.1 (1.08) | +64.1 (1.38) | +135.7 | 1.20 | 51.6% | 22.9 | 5.91 |

R per year, production vs dev #1: 2019 +1.4 / +12.6, 2020 -4.3 / -6.8, 2021 +26.5 / +69.7, 2022 +35.6 / +56.7, 2023 -3.7 / +6.3, 2024 +24.0 / +14.7,
2025 +22.0 / +46.9, 2026 +28.9 / +27.9. Dev #1's extra R comes mostly from 2021-22 and 2025; it trades the same days (same entries) with half the stop,
so twice the position size for the same risk, a 32% win rate and longer losing runs. Model 1 (1-minute OHLC) - a tight stop is the setting Model 1
judges least reliably. No version was profile-simulated or Model 4 confirmed (stopped at validation, as the plan requires).
