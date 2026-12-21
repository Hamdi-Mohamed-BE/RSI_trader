# Donchian Channel Scalper (XAUUSD) in Best 1-Step (2026-12-21)
Owner: "let's add it profile and find best fit for it either remove something or add as it's". study.py (variants + rule frozen before the runs), RESULTS.json. FTMO 1-Step $100k, 0.5% per EA, guard as installed,
2020-01-01 -> 2026-12-15, MC 2,000 paths, in-sample. Donchian lane with weekend / holiday flat: 222 trades +43.1R PF 1.51.
| Variant | EAs | Trades/month | /day | Stream R | PF | Closed DD R | Pass <=60/180 d | Lost | Median d | Funded $/month | 3 y median | Lost 12 m / 36 m |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CUR | 12 | 82.4 | 3.79 | +986.8 | 1.37 | 41.9 | 47.1/89.0% | 7.5% | 57 | $4,097 | $94.0k | 28 / 69% |
| ADD (as is) | 13 | 85.1 | 3.91 | +1,029.9 | 1.37 | 41.8 | 47.3/89.1% | 7.6% | 58 | $4,167 | $98.4k | 29 / 67% |
| **S_3WG (instead of 3 Way Gold)** | 12 | 80.6 | 3.71 | +1,016.8 | 1.39 | 40.9 | 49.1/90.1% | 7.1% | 57 | $4,319 | **$103.9k** | 28 / 66% |
| S_EMA3 | 12 | 81.8 | 3.76 | +1,004.6 | 1.37 | 40.5 | 49.6/89.5% | 7.7% | 54 | $4,374 | $96.0k | 29 / 68% |
| S_SEL | 12 | 84.4 | 3.88 | +1,020.7 | 1.37 | 41.8 | 47.8/88.8% | 8.0% | 57 | $4,156 | $95.4k | 29 / 67% |
| S_OVP | 12 | 82.9 | 3.82 | +1,004.7 | 1.37 | 38.6 | 46.7/88.8% | 8.5% | 58 | $4,123 | $91.1k | 30 / 69% |
| S_R3 (RSI VWAP + 3 Way Gold) | 11 | 76.3 | 3.51 | +1,002.5 | 1.40 | 40.1 | 47.0/88.3% | 8.7% | 58 | $4,224 | $88.2k | 33 / 72% |
| S_RSI | 12 | 80.8 | 3.72 | +1,015.6 | 1.38 | 41.1 | 45.9/87.4% | 9.4% | 58 | $4,106 | $85.5k | 32 / 71% |
| S_GBQL | 12 | 72.5 | 3.34 | +936.8 | 1.36 | 45.0 | 45.8/86.1% | 10.6% | 58 | $3,975 | $70.8k | 37 / 79% |
ADDNG (no guard): <=60/180 d 56.5/80.7%, lost 19.1%, 40 d (CUR no guard 54.8/80.0%, 19.6%, 43 d).
Verdict by the frozen rule: S_3WG wins (+10.5% funded 3-year median, pass +1.1 points, lost -0.4). ADD is +4.7%, just under the 5% limit. Caveats: best of 8 variants on one history;
"3 Way Gold removed without Donchian" was not run, so part of the gain may come from the removal. Not built.

## Control added after the results (control.py): N3WG = profile without 3 Way Gold, no Donchian (11 EAs, 6,505 trades, +973.7R)
Pass <=60/180 d 48.9/90.2%, lost 7.2%, median 57 d; funded $4,181/month, 3 y median $91.6k (mean $95.9k), lost 12 m / 36 m 30 / 69%; real dates lost <=12 m 52.7%.
S_3WG on the same measures: $103.9k (mean $102.4k), 28 / 66%, real dates 39.9%. CUR: $94.0k (mean $95.9k), 28 / 69%, 42.7%.
So removing 3WG explains the better challenge pass rate; Donchian explains the funded gain. Final pick: S_3WG (Donchian instead of 3 Way Gold). In-sample; not built (owner decision).
