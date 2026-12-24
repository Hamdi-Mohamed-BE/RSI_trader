# NQ pre-market box in Best 1-Step (2026-12-23) - verdict: keep the current profile
study.py (variants + rule frozen first), study_a1b2.py (owner: "ideally add A1 and B2 only"), table.py -> RESULTS.json, STREAMS.json. FTMO 1-Step $100k, guard as installed, 0.5% per EA,
2020-01-01 -> 2026-12-15, MC 2,000, in-sample. Lanes = MT5 runs (USTEC.dkm1, Model 1) + Exness commission; A1 / B2 were fitted on 2020-23. CUR = Best 1-Step Add Donchian S_3WG.
| Variant | EAs | Trades (/month, /day) | R | PF | DD R | Worst day | Pass <=60 / 180 d | Lost | Median d | Funded $/month | 3 y median | Lost 12 / 36 m |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CUR | 12 | 6,727 (80.6, 3.71) | +1,016.8 | 1.39 | 40.9 | -5.8 | 49.1 / 90.1% | 7.1% | 57 | $4,319 | $103.9k | 27.8 / 66.5% |
| + A1 + B2 | 14 | 8,099 (97.1, 4.46) | +1,384.5 | 1.41 | 55.4 | -6.8 | 52.8 / 90.0% | 7.5% | 53 | $4,691 | $98.8k | 32.0 / 71.0% |
| + A1 | 13 | 7,635 (91.5, 4.21) | +1,219.9 | 1.40 | 47.8 | -5.8 | 52.1 / 89.8% | 7.8% | 52 | $4,628 | $95.3k | 32.6 / 71.2% |
| + B2 | 13 | 7,191 (86.2, 3.96) | +1,181.4 | 1.41 | 45.0 | -6.8 | 50.8 / 90.2% | 7.2% | 54 | $4,506 | $105.8k | 27.9 / 66.5% |
| B2 instead of Selective V3 | 12 | 7,136 (85.5, 3.93) | +1,172.2 | 1.40 | 45.0 | -6.8 | 50.3 / 90.0% | 7.4% | 54 | $4,467 | $104.0k | 28.8 / 66.3% |
| + raw trend | 13 | 7,618 (91.3, 4.20) | +1,132.7 | 1.36 | 51.2 | -6.8 | 50.5 / 88.9% | 8.3% | 54 | $4,385 | $82.3k | 35.0 / 75.7% |
| raw trend instead of Selective | 12 | 7,563 (90.6, 4.17) | +1,123.6 | 1.36 | 52.1 | -6.8 | 50.3 / 88.7% | 8.6% | 54 | $4,382 | $82.7k | 35.0 / 76.0% |
| + raw plain box | 13 | 8,462 (101.4, 4.66) | +1,188.6 | 1.32 | 70.7 | -6.8 | 53.2 / 86.7% | 11.3% | 50 | $4,503 | $66.4k | 43.6 / 85.0% |
Rule: eligible = A1+B2, A1, B2, B2-for-Selective; best funded 3-year median = + B2 $105.8k = +1.8% vs CUR (needs > 5%) -> NO CHANGE. More EAs = more R and faster passing,
but the shared 09:30 Nasdaq risk (worst day -6.8R) loses more funded accounts. Nothing built or installed.
