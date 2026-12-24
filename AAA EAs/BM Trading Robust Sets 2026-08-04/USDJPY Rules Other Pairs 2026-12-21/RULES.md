# USDJPY rules on other pairs: transfer test (frozen 2026-12-21, before any run)

Owner 2026-12-21: "try the proven USDJPY rules on the other pairs! too" / "gbpjpy etc...". Out-of-sample TRANSFER test: the three USDJPY rules that work in the profile
or as light-green ideas are run UNCHANGED (same EX5, same inputs) on pairs they were never fitted to. Gotobi is excluded (Japanese settlement-day effect, USDJPY only).

## Rules (unchanged)
- LONDON = USDJPY London Open Momentum, production EX5 `ADX DI Deployment 2026-10-03/EA/london/Calyx London Open FX Momentum Pipeline EA.ex5`, Full EA preset
  (London 08:00, 60-min formation, Wed-Fri, ADX20 + DI, 5 ATR stop, BE at 0.75R, 16:00 London time exit), M15, risk 1%, adaptive governor off.
- G7 = NY 20:00-23:00 M1 range, stops both sides at 23:00 NY, SL other side, no TP, OCO, out 11:00 NY. G8 = Bucharest H1 00:00-06:00 range, stops at 06:00, SL other side,
  OCO, 1 trade a day, out 21:00 Bucharest. EX5 `USDJPY Range Breakouts Raw 2026-12-20/EA/USDJPY Range Breakouts.ex5`, risk 1%.

## Pairs
GBPJPY first, then EURJPY, AUDJPY, CADJPY, CHFJPY (only if the isolated tester has / downloads their history), then EURUSD, GBPUSD, AUDUSD, USDCHF, USDCAD.
USDJPY is re-run under the same settings as the reference.

## Method
Exness isolated tester, native Model 1 (M1 OHLC) screen, 150 ms, $10,000 per run, 2020-01-01 -> 2026-12-19 (data_split windows: development / validation /
OOS = last two calendar years). R = net / 1% of the balance at entry. Model 4 confirmation only for pairs that pass. Tester spreads before 2026 are too small
(spread check 2026-12-21): any pass needs a real-spread cost stress before use.

## Gate (per pair and rule)
PF >= 1.15; development and validation both > 0; positive without the best 5 days; three-way MC resample red <= 5% and randomize <= 10%; 2x costs > 0.
Owner rule: drop a pair / rule as soon as it is clearly bad. No optimisation.

## Outcome (2026-12-21, native Model 1, 33 runs, report.log / RESULTS.json)
USDJPY reference reproduces the earlier studies (London +110.6R, G7 +229.2R, G8 +185.6R). Gate passes: LONDON_EURJPY (656 trades 7.9/month, +51.3R PF 1.28,
dev/val/OOS +46.1/+11.0/-5.9R, MC 1.0/1.0%, 2x cost +45R) and LONDON_CADJPY (634, +54.8R PF 1.26, +40.4/+13.2/+1.2R, MC 1.6/0.9%, 2x +46R). Both weak 2025-26
(EURJPY 2025 -1.0R, 2026 -3.8R; CADJPY 2025 -5.9R, 2026 +8.5R); daily corr with USDJPY London 0.33 / 0.45 (same side on 83% / 91% of shared days).
Near misses: G7_GBPJPY +119.4R PF 1.12 (MC pass, corr 0.08 with USDJPY London), G7_CHFJPY +134R PF 1.14 (validation -44R), LONDON_EURUSD +33R PF 1.16 (MC randomize 43%).
Every other pair / rule fails; G7 / G8 lose on USDCAD (-137 / -140R), AUDUSD, USDCHF. Tester spreads before 2026 too small: real-spread stress still needed.
