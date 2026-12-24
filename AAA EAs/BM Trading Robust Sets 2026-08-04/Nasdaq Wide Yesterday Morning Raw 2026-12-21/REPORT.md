# E13 Nasdaq "wide yesterday" morning long - raw report 2026-12-22: passes every raw gate except MC randomize (16.4% red vs <= 10%)

RULES.md frozen 2026-12-21 (start 2019-07-16, written before the owner's from-2020 rule; 2020+ shown too). Exness USTEC native Model 4, $10k, 1x notional, 1R = 1% of balance (no stop).
MAIN and ALL = native runs of 2026-12-21. DATA PROBLEM 2026-12-22: the NOTWIDE / W10 / W15 runs of 12-22 lost EVERY Friday ("Market closed" at 10:01 NY):
the tester pulled the broker's holiday-week session table (Exness-MT5Trial15 bases updated ~21:57 local; Friday 2026-12-26 closed) and applies it to all
history. Those three are therefore rebuilt from the valid ALL run (same EA, same 10:01 -> 12:00 trade every weekday) on the days each filter selects
(derive.py; rebuilt day ratio agrees with the EA on 1,891 / 1,893 MAIN days and 99.8% of W10 / W15 Mon-Thu days). The invalid runs stay in native/.

| Version | Window | Trades | /month | /day | R | PF | Win % | Closed DD R |
|---|---|---|---|---|---|---|---|---|
| MAIN (> 1.2x) | All 2019-07 -> 2026-12 | 627 | 7.0 | 0.32 | +38.1 (+43.8%) | 1.26 | 58.1 | 9.5 |
| | From 2020 | 603 | 7.2 | 0.33 | +36.3 | 1.25 | 57.9 | 9.5 |
| | Dev | 372 | 7.0 | 0.32 | +22.1 | 1.24 | 57.0 | 7.5 |
| | Val 2024 | 78 | 6.5 | 0.30 | +6.8 | 1.61 | 62.8 | 2.2 |
| | Last 2 years | 177 | 7.4 | 0.34 | +9.1 | 1.22 | 58.2 | 9.5 |
| | Last 12 m | 85 | 7.1 | 0.33 | +8.8 | 1.47 | 57.6 | 7.4 |
| ALL (every morning) | All | 1,893 | 21.2 | 0.98 | -23.4 | 0.95 | 53.2 | 35.0 |
| NOTWIDE (control) | All | 1,266 | 14.2 | 0.65 | -61.3 | 0.80 | 50.9 | 63.8 |
| W10 (> 1.0x) | All | 947 | 10.6 | 0.49 | +18.6 | 1.08 | 55.5 | 11.4 |
| W15 (> 1.5x) | All | 328 | 3.7 | 0.17 | +27.2 | 1.35 | 58.2 | 7.5 |

MAIN years R: 2019 +1.8, 2020 +0.5, 2021 +1.8, 2022 +10.1, 2023 +7.8, 2024 +10.1, 2025 -2.9, 2026 +8.8. Equity DD 12.7%. Without best 5 days +20.5R.
Gates: PF 1.26 PASS; dev / val > 0 PASS; best-5 PASS; beats ALL and NOTWIDE PASS; random entry p 0.01 PASS (controls.py); 2x recorded costs +35.5R PASS;
MC resample 3.0% PASS; MC randomize 16.4% FAIL (drop-only 0%; the extra cost U[0, 0.1R] = up to 0.1% of price per trade, ~10x the real CFD cost,
on a +0.06R / trade edge). The effect is monotonic in the threshold (NOTWIDE -61R, 1.0x +19R, 1.2x +38R, 1.5x +27R on fewer trades).
Buy & hold USTEC price only (M1 export): +227.7% DD 37.7% (the filter earns far less than holding, but is out of the market 97% of the time).
Verdict: formal raw FAIL on one gate (MC randomize), otherwise a clean pass. Owner to tag. Not optimised, nothing installed.
