# NQ two-timeframe breakout (Algovibes E9) - raw test, REJECTED (2026-12-09)

Rules: RULES.md (sha ca75193d7693, frozen before the runs). EA `EA/NQ Two Timeframe Breakout Research EA.mq5` (0 errors / 0 warnings).
Native MT5 Model 1 (disk: 4.2 GB free), Exness CFDs, 2019-07-16 -> 2026-11-28, $10k, 1% risk to the flip stop, rounded up, 150 ms. Results `RESULTS.json`.
324 "market closed" rejects = flip retries while the market was shut; each flip filled at the next open (39 entries failed in total).

| Case | Trades | /month | /day | Win % | PF | Net R | Return | Eq DD | dev / val / OOS R |
|---|---|---|---|---|---|---|---|---|---|
| USTEC MAIN | 2,131 | 24.1 | 1.11 | 36.7 | 1.04 | +52.5 | +26.4% | 52.8% | +86.4 / +9.9 / -43.8 |
| USTEC RAND1 (random side) | 2,270 | 25.7 | 1.18 | 36.5 | 1.04 | +49.0 | +18.8% | 53.0% | +55.6 / +18.4 / -25.0 |
| USTEC RAND2 (random side) | 2,261 | 25.6 | 1.18 | 38.1 | 1.01 | +7.4 | -19.5% | 63.0% | +72.2 / -25.3 / -39.5 |
| USTEC STATE (no fresh cross) | 5,757 | 65.1 | 2.99 | 34.6 | 0.94 | -221.9 | -95.8% | 96.7% | -165.7 / +7.3 / -63.5 |
| USTEC A100 (ATR 100) | 1,977 | 22.4 | 1.03 | 39.5 | 1.07 | +71.3 | +62.6% | 50.8% | +66.2 / +33.0 / -27.8 |
| USTEC NOFLIP | 1,575 | 17.8 | 0.82 | 38.5 | 1.01 | +10.5 | -8.5% | 49.6% | +49.6 / -4.2 / -34.9 |
| US500 MAIN | 2,292 | 25.9 | 1.19 | 35.0 | 0.92 | -104.6 | -74.0% | 81.4% | -45.9 / -17.4 / -41.3 |
| US500 RAND1 | 2,361 | 26.7 | 1.23 | 37.5 | 0.97 | -44.1 | -52.7% | 64.7% | +11.5 / -5.1 / -50.6 |
| US30 MAIN | 2,337 | 26.4 | 1.22 | 33.8 | 0.89 | -146.0 | -82.7% | 86.8% | -107.6 / -19.6 / -18.8 |

- USTEC MAIN by year (R): 2019 -20.9, 2020 +11.8, 2021 +55.2, 2022 +22.1, 2023 +11.2, 2024 +22.8, 2025 -12.4, 2026 -37.3. Last 12 months -37.8R PF 0.80.
- Gates: PF 1.04 < 1.15 FAIL; OOS -43.8R FAIL; without the 5 best days -4.5R FAIL; MC resample 26.5% / randomize 98% red FAIL; 2x cost -27R FAIL.
  It does not beat random sides clearly (RAND1 +49R). Random-entry control not run (already failed).
- Futures-style ledger (USTEC prices x $2 per point, -$1.50 commission, -1 tick each way, no swap): 2021-2025 +$17,337 (1,422 trades, 284 / year;
  his +$32,754 with ~228 / year), 2020 -$97 (his +$2,241), 2026 -$11,560 (his -$2,260). Same pattern as his video: works in his fitting years, fails in 2026.
- CFD swap -$7,537 over the test (USTEC MAIN), because it holds overnight.
- Buy & hold (cached from `Viewer Nasdaq Day Trade Raw 2026-12-08`, Model 4, same dates): USTEC +26.9% (dev -22.7, val +15.9, OOS +6.8%), US500 +2.2%, US30 -14.9%.
- Verdict: REJECTED at the raw gate. No optimisation (his own test shows the optimised settings fail in 2026). Nothing installed or pushed.
