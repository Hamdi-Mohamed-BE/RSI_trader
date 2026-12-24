# E15 TTrades fractal model raw test 2026-12-22 - REJECTED (MAIN bad from the start; no controls run)

Python replay (engine.py, RULES.md frozen first) on read-only Exness USTEC M1 bars, 2020-01-01 -> 2026-12-19. Evidence type: Python replay, not native MT5.

| Window | Trades | /month | /day | R | PF | Win % | DD R |
|---|---|---|---|---|---|---|---|
| All 2020-26 | 460 | 5.5 | 0.25 | -90.3 | 0.73 | 27.0 | 103.6 |
| Dev 2020-23 | 276 | 5.8 | 0.27 | -64.9 | 0.68 | 25.7 | 69.2 |
| Val 2024 | 67 | 5.6 | 0.26 | -16.4 | 0.67 | 25.4 | 24.0 |
| Last 2 years | 117 | 4.9 | 0.22 | -9.0 | 0.89 | 30.8 | 18.0 |
| Last 12 m | 59 | 4.9 | 0.23 | -2.0 | 0.95 | 32.2 | 8.0 |
| Last 6 m | 30 | 5.0 | 0.23 | +3.0 | 1.16 | 36.7 | 4.0 |

Years R: 2020 -8.0, 2021 +2.2, 2022 -29.1, 2023 -31.0, 2024 -15.4, 2025 -9.0, 2026 0.0. Exits: 333 stops, 122 targets, 5 time. Longs -55.0R, shorts -35.2R.
2R needs > 33.3% winners; we get 27%. Median stop 14.3 pts (p25 8.3), so the 1.5-2.7 pt CFD spread costs ~0.15R per trade (~-70R of the -90R);
before spread it would still be about -20R, in line with Algovibes' own causal futures result (143 trades, 34.3% win, PF 0.90, -9.0R; coin-flip twins
as good). ElevenTrades' "up to 65% at 2R" is not reproduced. Approximation: NY offset per day block (DST switch nights). Nothing installed.
