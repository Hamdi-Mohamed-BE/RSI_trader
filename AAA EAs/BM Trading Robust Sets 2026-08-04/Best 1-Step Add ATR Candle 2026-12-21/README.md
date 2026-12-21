# Best 1-Step + XAU ATR Candle Breakout: FTMO 1-Step sims, 2026-12-21

Guarded FTMO 1-Step, $100k, 0.5% risk, 2020-01-01 -> 2026-12-15, Monte Carlo, in-sample. Weekend / holiday flat applied except ADDHOLD. Rule (frozen in study.py): pass at most 1 point below CUR, lost at most 1 point above.

**Verdict: REJECTED for the FTMO profile.** Every version fails the rule. ATR Candle wins about 17% of its trades; the long losing runs hit the loss limits.

CUR = 82.4 trades/month, 3.79/day, +987R, pass <=60/180 d 47.1/89.0%, lost 7.5%, 57 d, funded 3-year median $94.0k. Donchian swap (built): 90.1%, 7.1%, $103.9k.

| Version | Total R | PF | Closed DD R | Trades/month | /day | Pass <=60 d | Pass <=180 d | Lost | Median d | Funded $/month | 3-year median |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ADD | +1083.1 | 1.323 | 53.7 | 94.2 | 4.33 | 43.5% | 82.8% | 14.3% | 57 | $3,733 | $47.7k |
| ADDH | +1034.9 | 1.343 | 45.1 | 94.2 | 4.33 | 42.5% | 85.3% | 10.5% | 61 | $3,689 | $72.2k |
| BOTH | +1078.0 | 1.348 | 44.0 | 96.9 | 4.46 | 43.4% | 85.5% | 10.5% | 60 | $3,748 | $70.8k |
| S_RSI | +1068.7 | 1.329 | 47.0 | 89.9 | 4.13 | 42.9% | 80.6% | 16.2% | 57 | $3,665 | $43.2k |
| S_3WG | +1070.0 | 1.335 | 56.8 | 89.7 | 4.13 | 43.8% | 82.8% | 13.6% | 57 | $3,843 | $49.9k |
| S_SEL | +1073.9 | 1.322 | 54.7 | 93.5 | 4.3 | 43.8% | 82.1% | 15.0% | 54 | $3,722 | $45.5k |
| S_OVP | +1057.8 | 1.323 | 51.4 | 92.1 | 4.23 | 44.1% | 82.6% | 15.0% | 57 | $3,814 | $48.3k |
| S_EMA3 | +1057.8 | 1.324 | 52.2 | 90.9 | 4.18 | 45.4% | 83.0% | 14.1% | 54 | $3,892 | $49.1k |
| S_GBQL | +989.9 | 1.313 | 55.6 | 81.6 | 3.75 | 40.1% | 79.0% | 16.9% | 59 | $3,418 | $37.9k |
| S_R3 | +1055.6 | 1.342 | 49.9 | 85.4 | 3.93 | 42.0% | 81.0% | 16.3% | 58 | - | - |
| ADDHOLD | +1282.8 | 1.362 | 56.3 | 94.2 | 4.33 | 45.1% | 83.7% | 13.6% | 54 | - | - |
| ADDNG | +1083.1 | 1.323 | 53.7 | 94.2 | 4.33 | 49.8% | 66.2% | 33.6% | 38 | - | - |

ADD = 0.5%; ADDH = half risk; BOTH = Donchian instead of 3 Way Gold + ATR half risk; ADDHOLD = holds weekends (challenge only); ADDNG = no guard; S_x = ATR instead of that EA (S_R3 = instead of RSI VWAP and 3 Way Gold).
S_R3 funded run was still computing when this was written (2026-12-21 20:25); it already fails the challenge rule. Not tested: ATR Candle in the Exness no-guard profile. Nothing built.
