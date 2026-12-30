# Steady full optimisation (2026-12-30) - all 6 never-optimised EAs: KEEP INSTALLED

PLAN.md + Addendum A (owner: "what already optimized no need to recheck"). FTMO prices 2020-01-01 -> 2026-12-19 (US100.h20 = Dukascopy to 2021-09-20 then FTMO;
gold Jan-Sep 2021 Dukascopy), native Model 1 entries of the installed Packages/Steady12 EAs, trade-level exit replay (opt.py). Parity PASS on every EA
(PARITY.json: 99.7-100% of untrailed trades within 0.05R, totals within 2%). Pass A: 8-10 structure filters (direction, weekday, entry-time half);
pass B: 14,520 exit settings (11 stops, 10 targets, 3 break-even, 8 trails x 3 starts, original / hold exit). Dev 2020 -> 2023-12-19, validation 2024, OOS 2025-26.

| EA | Installed 2020-26 | Validation 2024 installed | Best dev finalist validation | Walk-forward | Recommendation |
|---|---|---|---|---|---|
| Nasdaq Efficiency Breakout | 1,061 trades (12.7/mo, 0.58/day) +288.8R win 39.9% | +54.9R R/DD 7.19 | +39.0R R/DD 3.69 | FAIL p 0.80 | KEEP |
| USDJPY Gotobi | 487 (5.8/mo) +78.3R win 53.0% | +14.4R 1.82 | +0.5R 0.17 | FAIL p 0.25 | KEEP |
| Gold Donchian Scalper | 223 (2.7/mo) +44.7R win 61.0% | +11.6R 2.21 | -1.9R | FAIL p 0.32 | KEEP |
| XAU RSI VWAP | 365 (4.4/mo) +15.3R win 68.5% | +3.8R 1.79 | -0.7R | FAIL p 0.63 | KEEP |
| US100 Selective ORB V3 | 103 (1.2/mo) +6.0R win 69.9% | -1.0R (18 trades) | +0.2R (5 trades) | FAIL (too few trades) | KEEP |
| ORB VP Volume Confirmed | 174 (2.1/mo) +16.4R win 38.5% | -0.5R | -2.1R | FAIL p 0.76 | KEEP |

Only Selective V3's pick (first half of entry times, 4R target, 1.5R trail from +0.5R, hold overnight) beat the installed version in 2024, on 5 trades;
walk-forward cannot run (< 30 trades per fold) -> not qualified. Limitations: entries fixed at the native fills (exits that end earlier do not create the
extra entries the EA would take); RSI VWAP / Donchian signal exits not recomputed; swap = average FTMO rate per lot-night (triple night counted).
Nothing changed in any SET / BAT. OPTIMIZATION.png, search/*.json, GATES.json.
