# USDJPY Bollinger 80 breakout - raw result (2026-12-25)

Rules in RULES.md (YouTube short mln4IsL_rZU). Native MT5 Model 1, USDJPY.exm1 (Exness M1, 24 h copy), 1 lot, 2020-01-01 -> 2026-12-19, 1R = $1,000. RESULTS.json, BALANCE.png.

| Version | Trades | /month | /day | R | PF | Win | Max DD | dev / val / OOS R | last 12 m | without best 5 days |
|---|---|---|---|---|---|---|---|---|---|---|
| MAIN (video rules) | 1,586 | 19.0 | 0.87 | +25.8R | 1.14 | 38.8% | 6.2R | +16.4 / +3.6 / +5.9 | +0.8R | +16.2R |
| LONG only | 834 | 10.0 | 0.46 | +32.1R | 1.39 | 42.4% | 4.4R | +20.6 / +4.2 / +7.3 | +0.4R | +23.8R |
| SHORT only | 752 | 9.0 | 0.41 | -6.2R | 0.94 | 34.7% | 11.6R | -4.2 / -0.6 / -1.5 | +0.4R | -15.9R |
| FRESH cross only | 1,533 | 18.3 | 0.84 | +20.0R | 1.12 | 38.8% | 6.0R | +12.1 / +2.0 / +5.9 | +1.0R | +10.3R |
| Random side (seed 1 / 2) | 2,751 / 2,740 | 32.9 | 1.51 | +9.3R / +10.9R | 1.05 | 42-44% | 8.7-10.0R | | | |

MAIN years: 2020 +3.0, 2021 +1.7, 2022 +10.2, 2023 +1.8, 2024 +4.1, 2025 +5.1, 2026 -0.0R. Average +0.016R ($16) per trade, avg win $332 / loss $183, median hold 6.5 h, swap -$480.
Trade count matches the video (~228 per year). A 0.5-pip slippage per side (~$6.5 per trade) would remove ~10R (~+15.5R left).

Verdict: FAILS the raw gate narrowly (PF 1.14 < 1.15; 2026 flat). The whole edge is the long side (+32R) in the 2020-24 USDJPY uptrend; shorts lose in every window.
Long-only is post hoc and depends on that drift. Random-side control is NOT clean: a random side on a band break exits on the next candle (median hold 0.5 h), so it is not comparable.
MC / cost stress / random entry not run. Nothing installed.
