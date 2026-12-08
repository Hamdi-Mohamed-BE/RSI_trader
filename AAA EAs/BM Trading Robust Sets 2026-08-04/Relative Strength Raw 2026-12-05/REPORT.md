# Relative Strength raw test - PASSES the raw gate (2026-12-05)

Rules: RULES.md (frozen before any run; Matteo Conti PDF page 6 "RELSTRENGTH_V3 - NQ against its ES beta", video _p0sQu9wsnk 19:05-19:08). Owner: "test it".
USTEC M1 with US500 M1 as the second series (Exness CFDs as NQ / ES proxies), native MT5 Model 4, $10k, 1% of balance to the stop (rounded up), 150 ms,
2019-07-16 -> 2026-11-28. Splits (data_split): dev -> 2023-11-28, validation -> 2024-11-28, OOS -> 2026-11-28. Real ticks only from 2026-01-01.
EA `EA/Relative Strength Research EA.mq5` (0/0, magic 26120510); study.py, controls.py, holidays.py, chart.py; RESULTS.json, CONTROLS.json, HOLIDAYS.json, BALANCE.png.
Effective start: early December 2019. Before that the 2019 CFD history lacks 20 "clean" RTH days (>= 380 bars), so 98 days were skipped.

## All years (R = 1% of balance to the stop)

| Version | Trades | /month | /day | R | PF | Win % | Avg win / loss R | Return | Eq DD | dev R | val R | OOS R | Random-entry p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **MAIN (z 1.25, beta)** | 990 | 11.2 | 0.52 | **+86.1** | **1.26** | 52.3 | 0.80 / -0.70 | +127.4% | 13.3% | +34.9 | +18.1 | +33.1 | 0.005 |
| LONG only | 498 | 5.6 | 0.26 | +49.2 | 1.31 | 55.8 | 0.75 / -0.72 | +60.6% | 7.6% | +22.9 | +9.6 | +16.8 | 0.005 |
| SHORT only | 492 | 5.6 | 0.26 | +37.0 | 1.22 | 48.8 | 0.87 / -0.68 | +41.8% | 12.6% | +12.1 | +8.5 | +16.4 | 0.015 |
| Z 1.0 | 1,141 | 12.9 | 0.59 | +73.6 | 1.19 | 51.5 | 0.79 / -0.71 | +99.7% | 13.4% | +31.6 | +16.5 | +25.5 | 0.010 |
| Z 1.5 | 868 | 9.8 | 0.45 | +87.1 | 1.30 | 53.0 | 0.82 / -0.71 | +130.5% | 13.5% | +36.9 | +14.7 | +35.5 | 0.005 |
| NOBETA (beta = 1) | 967 | 10.9 | 0.50 | +67.6 | 1.21 | 52.1 | 0.79 / -0.71 | +89.4% | 10.7% | +26.0 | +18.8 | +22.8 | 0.005 |
| OWNMOVE control (NQ move only) | 739 | 8.4 | 0.38 | +44.2 | 1.17 | 52.2 | 0.80 / -0.75 | +51.0% | 10.8% | +21.9 | +1.1 | +21.2 | 0.030 |
| RAND1 (random side) | 990 | 11.2 | 0.52 | -27.9 | 0.93 | 46.0 | | -27.2% | 48.1% | -11.9 | -20.8 | +4.8 | |
| RAND2 (random side) | 990 | 11.2 | 0.52 | -19.2 | 0.95 | 46.7 | | -20.7% | 38.1% | -9.7 | -27.0 | +17.5 | |

MAIN by year (R): 2019 -2.6, 2020 +13.4, 2021 +8.1, 2022 +19.2, 2023 -0.8, 2024 +20.1, 2025 +11.2, 2026 +17.4.
MAIN standard windows to 2026-11-28: 6m 86 trades +8.8R PF 1.32; 1y 156 +14.9R PF 1.32; 3y 449 +51.2R PF 1.36; 5y 730 +71.4R PF 1.30.
Last two months (2026-09-28 -> 11-28, retrospective): 34 trades (17/month, 0.78/day), +5.5R, PF 1.48, win 50%.
Exits: 642 of 990 at the 15:58 flat time; the rest at stop or target. Median hold 6 hours. No swap (never held overnight).

## Gate (MAIN): ALL PASS
- PF 1.26 >= 1.15; dev +34.9R and validation +18.1R (PF 1.38) > 0; without best 5 days +77.5R; 11.2 trades / month.
- Beats random sides (-27.9 / -19.2R) and the OWNMOVE control (+44.2R; validation only +1.1R). The relative (beta-residual) part adds value
  beyond the Nasdaq's own opening move.
- Random-entry control: p 0.005 (real mean +0.087R vs random median -0.002R).
- Three-way MC: resample 0.3% red, randomize 0.0% red. Cost stress: 2x +81.5R, 3x +76.9R (costs ~0.005R / trade).
- Buy & hold USTEC (cached): all +26.9% DD 75.3%; dev -22.7%, val +15.9%, OOS +6.8%.

## Caveats
- Frequency: the signal fires on about half of all trading days (|Z| >= 1.25), not the ~20-25% expected. The sheet's formula scales the 30-minute
  residual by the AVERAGE 1-minute RTH residual; the first 30 minutes are more volatile than an average session minute, so |Z| is larger. Formula kept as written.
- Sensitivities all positive (Z 1.0-1.5, beta = 1, each side alone): a broad result, not one lucky setting. Z 1.5 is slightly better (post hoc; not a pick).
- 2023 flat (-0.8R) and closed DD 13R. Generated ticks before 2026; CFDs, not NQ / ES futures.
- Execution: NYSE holidays are not skipped by the EA when CFD quotes exist (RULES assumed no RTH bars on holidays). 2 MAIN trades on holidays
  (2023-09-04 Labor Day etc.), -0.15R together; their closes hit "market closed" retries (the 170 rejected requests). Effect negligible (HOLIDAYS.json).
- Gross vs his numbers: not comparable (his PDF shows no backtest for this page).

## Recommendation
Survivor for stage 5 (full optimisation pipeline + walk-forward + Monte Carlo) and a Best 1-Step add test: MAIN. Owner decision.
Nothing optimised, installed or pushed.
