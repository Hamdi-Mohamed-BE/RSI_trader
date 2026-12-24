# Turnaround Tuesday on US30 / US100 (2026-12-24): passes everything except the no-SMA control -> strict gate FAIL; US100 the better one
RULES.md frozen first. Same EX5 as DE40 (5819adee). Native MT5 Model 1 on US30.exm1 / USTEC.exm1 (Exness M1 bars, 24 h sessions), $10k, $10k notional, 1R = $100, 2020-01-01 -> 2026-12-19, commission added.
| (MT5, after costs) | Trades (/month, /day) | R | % | PF | Win | Closed DD | Equity DD | w/o best 5 days | dev / val / OOS / last 12 m |
|---|---|---|---|---|---|---|---|---|---|
| US30 MAIN | 143 (1.7, 0.08) | +43.7R | +43.9% | 1.64 | 55.9% | 8.6R | 10.2% | +13.0 | +29.1 / +1.8 / +12.8 / +7.8 |
| US100 MAIN | 142 (1.7, 0.08) | +68.4R | +69.0% | 1.77 | 60.6% | 12.1R | 10.2% | +38.2 | +40.7 / +9.3 / +18.4 / +16.6 |
| US30 Tue / Wed / Thu entry | | +23.9 / -9.4 / -12.3R | | 1.26 / 0.91 / 0.88 | | | | | |
| US100 Tue / Wed / Thu entry | | +36.2 / -20.8 / -57.0R | | 1.32 / 0.87 / 0.70 | | | | | |
| US30 every Monday (no SMA) | 359 (4.3, 0.20) | +51.6R | | 1.37 | | 12.9R | | | val -5.5R |
| US100 every Monday (no SMA) | 359 (4.3, 0.20) | +95.9R | | 1.48 | | 18.6R | | | |
Years MAIN US30: 2020 +25.0, 2021 +3.3, 2022 +2.5, 2023 -1.7, 2024 +1.3, 2025 +5.5, 2026 +7.8. US100: +29.1, +1.6, +3.6, +6.4, +8.4, +2.7, +16.6.
Random entry p 0.005 / 0.005; MC resample 1.6 / 0.3%, randomize 0 / 0%; 2x cost +39.2 / +61.9R. Buy & hold price only US30 +73.8% DD 38.5%, US100 +218.4% DD 37.7%.
Gate: every item passes EXCEPT "beats NOSMA": every-Monday buying earns more R in total (2.5x the trades); per trade MAIN is better (US30 0.31 vs 0.14R, US100 0.48 vs 0.27R).
2020 (COVID) is 57% of US30's R and 43% of US100's (without 2020: US30 +18.6R / 6 y, US100 +39.3R, DAX +48.2R). Corr with the DAX version 0.72 (US30) / 0.55 (US100),
100-107 of ~143 Mondays shared: the same Monday-dip bet on three indices. No stop (fixed $10k notional). Nothing optimised, installed or pushed.
