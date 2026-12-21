# Best 1-Step without XAU RSI VWAP (2026-12-21)
Owner: "do it" (RSI VWAP on/off after MT5 vs Python Ticks 2026-12-21). study.py (rule frozen before the run), RESULTS.json. FTMO 1-Step $100k, 0.5% per EA, 2020-01-01 -> 2026-12-15, in-sample.
| Guard on | Trades/month | /day | Stream R | PF | Closed DD R | Pass <=30/60/90/180 d | Lost | Median d | Real dates pass / lost | Funded $/month | 3 y median | Lost 12 m / 36 m |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CUR (12 EAs) | 82.4 | 3.79 | +986.8 | 1.37 | 41.9 | 19.7/47.1/68.3/89.0% | 7.5% | 57 | 86.0 / 10.9% | $4,097 | $94.0k | 28 / 69% |
| Without RSI VWAP (11) | 78.1 | 3.59 | +972.4 | 1.38 | 41.1 | 18.7/46.6/67.1/88.7% | 7.7% | 58 | 84.2 / 14.6% | $4,117 | $88.8k | 31 / 71% |
No guard: 53.5/79.9% (<=60/180 d), lost 19.7%, 45 d vs CUR 54.8/80.0%, 19.6%, 43 d.
Rule: pass -0.3 points (limit -1) OK, lost +0.15 (limit +1) OK, 3-year funded median -5.5% (limit -5%) FAILS narrowly -> KEEP. The two are close to a tie; the sims use the MT5 trades, which flatter RSI VWAP.
