# Noise Band 15M raw test - REJECTED (2026-12-04)

Rules: RULES.md (frozen before any run; from Matteo Conti's sheet page 07/07, video _p0sQu9wsnk 19:21-19:26). Owner: "let's run the tests raw for now".
USTEC M15 (Exness CFD as NQ proxy), native MT5 Model 4, $10k, 1% of balance to the 50-pt stop (rounded up), 150 ms,
2019-07-16 -> 2026-11-28. Splits (data_split): dev -> 2023-11-28, validation -> 2024-11-28, OOS -> 2026-11-28.
Real ticks only from 2026-01-01; earlier ticks generated. His own in-sample (2020-10 -> 2025-01) overlaps our window.
EA `EA/Noise Band 15M Research EA.mq5` (0/0); study.py, controls.py, chart.py; RESULTS.json, CONTROLS.json, BALANCE.png.

## All years (R = 1% of balance)

| Version | Trades | /month | /day | R | PF | Win % | Return | Eq DD | dev R | val R | OOS R |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MAIN (sheet) | 4,692 | 53.1 | 2.44 | -25.0 | 0.98 | 61.4 | -29.4% | 58.6% | -46.9 | -22.0 | +43.9 |
| NOTRAIL | 4,536 | 51.3 | 2.36 | -28.3 | 0.98 | 65.5 | -32.4% | 56.9% | -46.7 | -16.2 | +34.6 |
| NOREENTRY (1/day) | 1,079 | 12.2 | 0.56 | -19.2 | 0.94 | 57.3 | -19.2% | 31.5% | -29.7 | +2.4 | +8.1 |
| H24 (midnight anchors) | 6,054 | 68.5 | 3.15 | -101.5 | 0.95 | 61.2 | -68.2% | 79.3% | -84.0 | -39.1 | +21.6 |
| PCT (0.20% / 0.10%) | 5,537 | 62.6 | 2.88 | -323.8 | 0.84 | 61.6 | -96.6% | 97.6% | -308.8 | -43.7 | +28.7 |
| RAND1 (random side) | 5,413 | 61.2 | 2.82 | -304.0 | 0.81 | 53.4 | -95.7% | 96.1% | -199.0 | -35.0 | -70.0 |
| RAND2 (random side) | 5,361 | 60.6 | 2.79 | -224.6 | 0.85 | 54.7 | -90.4% | 92.3% | -172.8 | -57.7 | +5.9 |

MAIN by year (R): 2019 -1.8, 2020 -15.6, 2021 -5.1, 2022 -23.4, 2023 -2.8, 2024 -14.7, 2025 +9.6, 2026 +28.8.
MAIN standard windows to 2026-11-28: 6m 416 trades +10.8R PF 1.09; 1y 799 +25.7R PF 1.11; 3y 2,172 +21.9R PF 1.03; 5y 3,561 -0.1R PF 1.00.
Frequency matches his card (about 56 trades/month); his 2,872-trade backtest is not reproduced as profitable on USTEC.

## Gate (MAIN)
- PF >= 1.15: FAIL (0.98). Dev and validation > 0: FAIL (-46.9 / -22.0R). Without best 5 days: FAIL (-48.2R).
- Beats random-direction controls: PASS (-25R vs -304 / -225R). Random-entry control (200 copies): PASS p 0.045 (mean R -0.005 vs random median -0.018).
- MC resample red 70.4%, randomize 100%: FAIL. 2x costs -84.1R: FAIL (costs about 0.0126R a trade; before costs about +34R over 7 years).
- Buy & hold USTEC (cached): all +26.9% DD 75.3%; dev -22.7%, val +15.9%, OOS +6.8%.

## Reading
- The direction signal carries some information (beats random sides and random entries), but a 25-pt target against a 50-pt stop
  needs about 67% wins; MAIN wins 61%, so it loses after costs. Only 2025-26 is positive (the OOS +43.9R), which is the period of his live run.
- The fixed 50/25 points is the reason the old years look worse in price terms; the percent version (PCT) is far worse, so the
  recent profit is NOT explained by the fixed-point size being "fair" only now.
- Exits: MAIN closed 607 positions by the trail and 299 at 14:30 CT; most by stop / target.
- Execution notes: 5,532 "market closed" close retries on 2024-05-27 and 2024-07-03 (holiday sessions; positions closed at the reopen);
  1 trade held overnight (2024-12-24 -> 12-25). 125 days without a valid band (missing bars / history start).

REJECTED at the raw gate. No optimisation. Nothing installed or pushed.
