# G9 Range Breakout DE40 - raw test (2026-12-21) - FAILS the raw gate

Rules: RULES.md (frozen before the runs). Exness DE30 (DAX 40), M1, NY 01:00-04:00 range, buy / sell stop at 04:00 NY, SL other side, no target, OCO, out 11:00 NY.
Native MT5 Model 4, 150 ms, $10,000, 1% risk to the stop, 2019-07-16 -> 2026-12-19 (real ticks from 2026-01; generated before). EA = unchanged USDJPY study research EA.

| Window | Trades | /month | /day | R | PF | Win % | Closed DD R |
|---|---|---|---|---|---|---|---|
| All 2019-07 -> 2026-12 | 1,737 | 19.5 | 0.90 | +54.7 | 1.09 | 45.5 | 30.2 |
| Development -> 2023-12-19 | 1,035 | 19.5 | 0.90 | -8.7 | 0.98 | 44.0 | 30.2 |
| Validation 2024 | 229 | 19.0 | 0.88 | +29.7 | 1.41 | 48.5 | 5.4 |
| OOS last 2 years | 473 | 19.7 | 0.91 | +33.8 | 1.20 | 47.4 | 12.8 |
| Last 12 months | 240 | 20.0 | 0.92 | +18.4 | 1.21 | 47.5 | 12.8 |

R per year: 2019 (Jul-) -5.1, 2020 -11.9, 2021 +4.0, 2022 +17.5, 2023 -13.4, 2024 +28.1, 2025 +19.2, 2026 +16.4.
Native return +59.5%, equity DD 28.2% (MT5 relative); Sharpe 0.49; 54% of months profitable; max loss streak 10. Exits: 429 stop-outs, 1,308 time exits at 11:00 NY.
Controls: random-hour RANDHOUR1 -8.4R PF 0.98, RANDHOUR2 -70.9R PF 0.87 (beaten); random-entry control p 0.119 (FAIL, needs <= 0.10).
Three-way MC: resample red 7.7% (FAIL, <= 5%), randomize 99.4% (FAIL). Cost stress 2x costs +44.2R (pass). Without the 5 best days +28.6R (pass).
Buy & hold DE30 price only (no swap; benchmark EA refuses EUR symbols): all +106.0% DD 42.4%, OOS +27.1%, last 12 m +5.4%.
Rejected requests (6,988) = cancel retries of two pending stops while the market was closed on the 2025-06-22 data-gap weekend; no trade effect.

Gate: PF 1.09 < 1.15 FAIL; development negative FAIL; random-entry p 0.119 FAIL; MC FAIL; beats both random-hour controls; frequency, best-5-days and 2x cost pass.
Verdict: REJECTED at the raw gate. Profit only since 2024 (validation + OOS), development 2019-23 lost. No optimisation (needs owner approval). Nothing installed.
