# Raw Larry Williams Nasdaq breakout in Best 1-Step (2026-12-23) - verdict: keep the current profile
study.py (variants + rule frozen first), table.py -> RESULTS.json, STREAMS.json. Lane = MT5 run of the raw rule + PROTECTIVE STOP at the opposite level (the guard needs a stop;
LW Breakout Optimization 2026-12-23/native/nw-USTEC.dkm1-LW_STOP-all): 1,311 trades +78.3R PF 1.29, every year 2020-26 positive, daily corr with the profile 0.41.
FTMO 1-Step $100k, guard as installed, 0.5% per EA, 2020-01-01 -> 2026-12-15, MC 2,000, in-sample.
| Variant | EAs | Trades (/month, /day) | R | PF | DD R | Worst day | Pass <=60 / 180 d | Lost | Median d | Hist 2020-23 pass / lost | Funded $/month | 3 y median | Lost 12 / 36 m |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CUR | 12 | 6,727 (80.6, 3.71) | +1,016.8 | 1.39 | 40.9 | -5.8 | 49.1 / 90.1% | 7.1% | 57 | 82.7 / 9.4% | $4,319 | $103.9k | 27.8 / 66.5% |
| + LW | 13 | 8,038 (96.3, 4.43) | +1,095.2 | 1.38 | 43.7 | -6.4 | 51.2 / 90.5% | 7.5% | 54 | 79.7 / 17.6% | $4,356 | $97.1k | 29.8 / 68.5% |
| LW instead of Selective V3 | 12 | 7,983 (95.7, 4.40) | +1,086.0 | 1.38 | 43.7 | -6.4 | 51.8 / 90.5% | 7.6% | 54 | 79.8 / 17.6% | $4,380 | $96.2k | 30.6 / 69.2% |
Rule: both eligible on the MC challenge (pass +0.4, lost +0.4-0.5 points) but funded 3-year median falls 6.5-7.4% (needs +5%) -> NO CHANGE. Start dates 2020-23 lose almost twice as
often (17.6% vs 9.4%). Same cause as the NQ box: another 09:30 Nasdaq trade (corr 0.41) -> worse days. Nothing built or installed.
