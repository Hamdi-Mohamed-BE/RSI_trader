# MT5 vs Python on real ticks, EA by EA (2026-12-21)

Same trades re-run on Dukascopy real ticks (compare.py docstring). Gross price R (no commission / swap). From 2020-01-01. "% at 0.5%" = R x 0.5 (no compounding).
MT5 - Python > 0 means MT5 is MORE optimistic than the Python replay. Verdict: IN LINE = |diff| <= 0.03R per trade and <= 15% of the total;
MT5 MORE CAUTIOUS = MT5 below Python beyond that; when MT5 is above Python: CHECK = <= 0.08R and <= 35%, else OUT OF LINE.

| EA | Tag | Symbol | Trades | /month | /day | MT5 R | Python R | MT5 - Python R | per trade | % at 0.5% (MT5 / Py) | Corr | Same sign | Within 0.1R | Entry gap (R, median) | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Nasdaq 5M Momentum | profile | USTEC | 1377 | 16.5 | 0.76 | +151.9 | +185.1 | -33.2 | -0.024 | +76.0% / +92.5% | 0.997 | 99.3% | 87.7% | +0.008 | MT5 MORE CAUTIOUS |
| Overnight Bias ORB | profile | USTEC | 751 | 9.0 | 0.41 | +124.1 | +142.4 | -18.3 | -0.024 | +62.0% / +71.2% | 0.994 | 99.3% | 86.0% | +0.032 | IN LINE |
| Morning Momentum | profile | USTEC | 255 | 3.1 | 0.14 | +118.8 | +127.8 | -9.1 | -0.036 | +59.4% / +63.9% | 0.988 | 98.8% | 82.7% | +0.012 | MT5 MORE CAUTIOUS |
| Nasdaq Efficiency Breakout | profile | USTEC | 1068 | 12.8 | 0.59 | +249.4 | +299.6 | -50.2 | -0.047 | +124.7% / +149.8% | 0.991 | 99.5% | 71.2% | +0.026 | MT5 MORE CAUTIOUS |
| US100 Selective ORB V3 | profile | USTEC | 55 | 0.7 | 0.03 | +9.5 | +9.3 | +0.3 | +0.005 | +4.8% / +4.7% | 0.999 | 100.0% | 100.0% | +0.023 | IN LINE |
| ORB VP Volume Confirmed | profile | XAUUSD | 179 | 2.2 | 0.1 | +26.8 | +21.9 | +4.8 | +0.027 | +13.4% / +10.9% | 0.997 | 95.0% | 87.7% | -0.019 | CHECK |
| USDJPY London Open | profile | USDJPY | 653 | 7.9 | 0.36 | +116.4 | +124.1 | -7.7 | -0.012 | +58.2% / +62.0% | 0.996 | 91.9% | 95.9% | +0.000 | IN LINE |
| USDJPY Gotobi | profile | USDJPY | 493 | 5.9 | 0.27 | +114.2 | +123.9 | -9.7 | -0.020 | +57.1% / +62.0% | 0.984 | 98.6% | 87.8% | +0.008 | IN LINE |
| Gold Breakout QL | profile | XAUUSD | 1062 | 12.8 | 0.59 | +100.5 | +116.0 | -15.5 | -0.015 | +50.2% / +58.0% | 0.983 | 96.8% | 86.2% | +0.008 | IN LINE |
| 3 Way Gold | profile | XAUUSD | 375 | 4.5 | 0.21 | +37.2 | +31.6 | +5.6 | +0.015 | +18.6% / +15.8% | 0.991 | 99.5% | 93.3% | -0.008 | CHECK |
| EMA3 | profile | XAUUSD | 280 | 3.4 | 0.15 | +64.0 | +62.5 | +1.5 | +0.005 | +32.0% / +31.2% | 0.998 | 100.0% | 95.7% | -0.004 | IN LINE |
| XAU RSI VWAP | profile | XAUUSD | 360 | 4.3 | 0.2 | +17.5 | +5.4 | +12.1 | +0.033 | +8.8% / +2.7% | 0.99 | 99.4% | 91.1% | -0.012 | OUT OF LINE |
| G7 USDJPY Breakout NYC | light green (today) | USDJPY | 1758 | 21.1 | 0.97 | +243.7 | +311.8 | -68.1 | -0.039 | +121.8% / +155.9% | 0.99 | 98.4% | 84.9% | +0.016 | MT5 MORE CAUTIOUS |
| G8 USDJPY Breakout Daily | light green (today) | USDJPY | 1568 | 18.8 | 0.86 | +201.7 | +243.0 | -41.2 | -0.026 | +100.8% / +121.5% | 0.993 | 99.0% | 89.0% | +0.015 | MT5 MORE CAUTIOUS |
| G10 Turnaround Tuesday DE40 | yellow (today) | DE30 | 158 | 1.9 | 0.09 | +69.3 | +70.6 | -1.2 | -0.008 | +34.6% / +35.3% | 1.0 | 99.4% | 98.1% | +0.012 | IN LINE |
| G1 Donchian Scalper XAU | yellow (12-20) | XAUUSD | 227 | 2.7 | 0.13 | +50.7 | +49.8 | +1.0 | +0.004 | +25.4% / +24.9% | 0.994 | 100.0% | 89.9% | -0.010 | IN LINE |

Profile total (12 EAs, 6906 trades): MT5 +1130.3R vs Python +1249.6R, difference -119.3R (-0.017R per trade); at 0.5%: +565.1% vs +624.8%.

## By year (MT5 R / Python R / trades)

- Nasdaq 5M Momentum: 2020 +3.9 / +11.4 (204), 2021 +27.2 / +36.3 (204), 2022 +36.9 / +43.7 (199), 2023 +3.4 / +9.6 (196), 2024 +29.0 / +32.8 (195), 2025 +23.5 / +22.2 (202), 2026 +27.9 / +29.2 (176)
- Overnight Bias ORB: 2020 +13.0 / +15.8 (100), 2021 +5.2 / +10.4 (111), 2022 +26.9 / +31.0 (119), 2023 +13.0 / +17.7 (103), 2024 +35.1 / +36.5 (117), 2025 +7.1 / +7.1 (102), 2026 +23.9 / +23.9 (98)
- Morning Momentum: 2020 +4.4 / +5.5 (31), 2021 +16.0 / +17.3 (42), 2022 +39.2 / +40.1 (39), 2023 +3.2 / +3.3 (34), 2024 +10.7 / +10.1 (36), 2025 +6.5 / +10.8 (40), 2026 +38.9 / +40.7 (33)
- Nasdaq Efficiency Breakout: 2020 +15.9 / +20.6 (148), 2021 +32.6 / +48.4 (164), 2022 +78.1 / +86.3 (158), 2023 +19.3 / +30.5 (168), 2024 +44.7 / +52.3 (160), 2025 +20.2 / +22.9 (136), 2026 +38.6 / +38.7 (134)
- US100 Selective ORB V3: 2020 -0.5 / -0.5 (10), 2021 -1.3 / -1.4 (10), 2022 +3.5 / +3.4 (10), 2023 +1.1 / +1.1 (9), 2024 +3.1 / +3.1 (7), 2025 +2.0 / +1.9 (4), 2026 +1.7 / +1.6 (5)
- ORB VP Volume Confirmed: 2020 -7.1 / -7.6 (38), 2021 -4.0 / -3.6 (19), 2022 +8.3 / +7.3 (32), 2023 +0.1 / -0.3 (19), 2024 +4.9 / +3.8 (23), 2025 +8.6 / +7.2 (23), 2026 +15.9 / +15.2 (25)
- USDJPY London Open: 2020 +18.1 / +20.5 (96), 2021 +5.5 / +7.5 (104), 2022 +19.4 / +20.2 (81), 2023 +12.0 / +13.6 (99), 2024 +33.9 / +33.8 (93), 2025 +9.4 / +9.5 (99), 2026 +18.1 / +19.0 (81)
- USDJPY Gotobi: 2020 +12.9 / +15.1 (70), 2021 +5.2 / +5.6 (71), 2022 +26.8 / +29.3 (72), 2023 +16.5 / +17.5 (71), 2024 +20.1 / +23.0 (71), 2025 +22.4 / +26.6 (70), 2026 +10.3 / +6.8 (68)
- Gold Breakout QL: 2020 +16.3 / +18.1 (142), 2021 +13.0 / +18.6 (143), 2022 +10.4 / +13.2 (160), 2023 +17.3 / +17.3 (166), 2024 +13.7 / +15.9 (161), 2025 +18.7 / +19.3 (164), 2026 +11.0 / +13.5 (126)
- 3 Way Gold: 2020 +6.7 / +6.8 (40), 2021 -9.5 / -9.2 (64), 2022 +3.7 / +2.9 (50), 2023 +19.2 / +14.3 (61), 2024 +2.9 / +2.5 (56), 2025 +10.6 / +10.3 (61), 2026 +3.7 / +4.0 (43)
- EMA3: 2020 +2.5 / +2.8 (42), 2021 +3.6 / +3.5 (22), 2022 +8.8 / +8.2 (41), 2023 +8.7 / +7.7 (38), 2024 +8.6 / +8.4 (44), 2025 +15.7 / +15.4 (49), 2026 +16.1 / +16.4 (44)
- XAU RSI VWAP: 2020 -5.0 / -5.7 (44), 2021 -6.0 / -7.4 (61), 2022 +3.6 / +1.3 (58), 2023 +1.7 / -2.2 (58), 2024 +12.1 / +10.7 (42), 2025 +6.0 / +5.3 (39), 2026 +5.1 / +3.5 (58)
- G7 USDJPY Breakout NYC: 2020 +47.6 / +61.8 (248), 2021 +31.2 / +35.7 (253), 2022 +52.1 / +58.3 (254), 2023 +3.6 / +20.4 (253), 2024 +29.9 / +39.4 (254), 2025 +61.8 / +70.4 (253), 2026 +17.5 / +25.9 (243)
- G8 USDJPY Breakout Daily: 2020 +36.7 / +46.7 (230), 2021 +34.4 / +39.4 (228), 2022 +60.1 / +64.1 (226), 2023 -10.1 / -2.6 (228), 2024 +30.6 / +34.0 (228), 2025 +32.0 / +37.7 (213), 2026 +17.9 / +23.6 (215)
- G10 Turnaround Tuesday DE40: 2020 +17.2 / +17.4 (21), 2021 +6.2 / +6.2 (20), 2022 +9.2 / +9.8 (32), 2023 +7.1 / +7.6 (24), 2024 +2.7 / +2.9 (15), 2025 +4.9 / +4.7 (19), 2026 +22.1 / +21.9 (27)
- G1 Donchian Scalper XAU: 2020 +5.6 / +4.6 (36), 2021 +15.4 / +15.4 (34), 2022 +0.0 / -0.0 (35), 2023 +9.1 / +9.0 (29), 2024 +8.5 / +9.0 (31), 2025 +7.2 / +6.8 (30), 2026 +4.9 / +5.0 (32)

## Skipped trades (no Dukascopy ticks)

- Nasdaq 5M Momentum: 1 {'no ticks': 0, 'no tick within 2 min of entry': 1}
- Overnight Bias ORB: 1 {'no ticks': 0, 'no tick within 2 min of entry': 1}

Limits: trailing / moved stops are not re-simulated (those exits use the MT5 exit time); Dukascopy is a different feed (its own prices and spreads);
MT5 entry fills include the tester delay; costs (commission / swap) excluded on both sides. A big difference means the MT5 result depends on its own price feed.
