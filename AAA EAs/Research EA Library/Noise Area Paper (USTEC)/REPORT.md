# Noise Area (paper rules) raw test - USTEC PASSES (volatility sizing all gates; 1x notional all but MC randomize), US500 FAILS (2026-12-04)

Rules: RULES.md (frozen before any run): Zarattini / Aziz / Barbon (2024) "Beat the Market" after the sheet version (`Noise Band 15M Raw 2026-12-04/`) was rejected.
Owner: "do it". USTEC / US500 M1 (Exness CFDs), native MT5 Model 4, $10k, 150 ms, 2019-07-16 -> 2026-11-28. Splits (data_split): dev -> 2023-11-28,
validation -> 2024-11-28, OOS -> 2026-11-28. Real ticks only from 2026-01-01. EA `EA/Noise Area Paper Research EA.mq5` (0/0); study.py, controls.py, chart.py;
RESULTS.json, CONTROLS.json, BALANCE.png. No stop: R = net / 1% of the balance at entry (book-keeping unit only).

## All years

| Version | Trades | /month | /day | R | PF | Win % | Return | Eq DD | dev R | val R | OOS R |
|---|---|---|---|---|---|---|---|---|---|---|---|
| USTEC PAPER (1x notional, MAIN) | 1,511 | 17.1 | 0.79 | +70.5 | 1.27 | 41.0 | +96.4% | 8.7% | +44.8 | +2.4 | +23.4 |
| USTEC DYN (2% vol target, cap 4x) | 1,511 | 17.1 | 0.79 | +108.0 | 1.25 | 41.0 | +174.2% | 18.9% | +71.3 | +8.2 | +28.5 |
| USTEC EMA20 trail | 1,496 | 16.9 | 0.78 | +65.8 | 1.24 | 40.5 | +87.2% | 9.7% | +42.4 | +2.0 | +21.4 |
| USTEC 20-day sigma | 1,459 | 16.5 | 0.76 | +67.4 | 1.25 | 39.5 | +90.2% | 11.4% | +50.4 | +1.4 | +15.6 |
| USTEC RAND1 / RAND2 (random side) | 1,511 | 17.1 | 0.79 | +16.8 / -0.6 | 1.06 / 1.00 | 48-49 | +14.8% / -3.5% | 31.5% / 22.7% | | | |
| US500 PAPER | 1,554 | 17.6 | 0.81 | +13.3 | 1.06 | 38.2 | +12.2% | 12.6% | +11.4 | -4.5 | +6.4 |
| US500 DYN | 1,554 | 17.6 | 0.81 | +46.0 | 1.10 | 38.2 | +46.8% | 24.3% | +44.2 | -1.4 | +3.2 |
| US500 RAND1 | | | | -49.5 | | | | | | | |

USTEC PAPER by year (R): 2019 -0.7, 2020 +10.1, 2021 +8.8, 2022 +13.2, 2023 +10.7, 2024 +7.4, 2025 +10.9, 2026 +10.1. Avg win / avg loss 1.82 (DYN 1.78).
Standard windows to 2026-11-28 (PAPER): 6m +10.5R PF 1.61; 1y +8.9R PF 1.27; 3y +25.7R; 5y +55.3R PF 1.29.
Last two months (2026-09-28 -> 11-28, retrospective, viewed): 39 trades, win 51.3%; PAPER +6.3% PF 1.90; DYN +9.5% PF 2.01, closed DD 2.5%.

## Gate
- USTEC PAPER: PF 1.27, dev / val > 0, without best 5 days +47.7R, random-entry control p 0.005, beats random sides, 2x costs +64.2R, MC resample 0% red: PASS.
  MC randomize 71.2% red (cost-only 100%, drop-only 0%): FAIL. With no stop, the 0.05R extra cost = about 15 index points a trade (far above the real spread);
  this is an R-unit artifact of fixed notional, disclosed, not waived.
- USTEC DYN: every gate PASSES (MC 0 / 0.7%).
- US500: FAIL (validation negative, random-entry p 0.124). The paper's market was SPY; on our CFD data the edge is in the Nasdaq.
- Buy & hold (cached): USTEC +26.9% DD 75.3%; US500 +2.2%.

## Caveats
- Validation year weak (PAPER +2.4R, DYN +8.2R). 360 "market closed" close retries on 2024-05-27, 2024-07-03, 2025-07-03 (early-close holidays);
  2 trades crossed a holiday (2021-11-26 -> 11-28, 2024-12-24 -> 12-25). Older ticks are generated.
- Survivor for stage 5: USTEC (DYN / PAPER), owner decision. No optimisation. Nothing installed or pushed.
- Added to Best 1-Step under the guard: `Best 1-Step Add Noise Area 2026-12-05/` - worse, not added.
