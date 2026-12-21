# Best 1-Step: USDJPY London replaced by G7 / G8 / merged (2026-12-21)
Owner: "show me ftmo sim results diff when we change usdjpy london with G7 and G8 and the mixed version". study.py, table.py -> RESULTS.json. FTMO 1-Step $100k, 0.5% per EA,
guard as installed, REINSTALL funded, MC 2,000 paths, window 2020-01-01 -> 2026-12-15 (owner rule; current profile re-run on the same window). In-sample; no weekend / news closes modelled.

| Profile | Trades/month | /day | Stream R | PF | Closed DD R | Worst day R | Pass <=30/60/90/180 d | Lost | Median d | Funded $/month | 3 y median | Lost 12 m / 36 m |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CUR current (USDJPY London) | 82.4 | 3.79 | +986.8 | 1.37 | 41.9 | -5.81 | 19.7/47.1/68.3/89.0% | 7.5% | 57 | $4,097 | $94.0k | 28 / 69% |
| RG7 G7 instead | 95.4 | 4.39 | +1,102.5 | 1.33 | 37.2 | -6.21 | 21.5/53.5/71.2/87.7% | 10.1% | 51 | $4,341 | $64.9k | 43 / 83% |
| RG8 G8 instead | 93.2 | 4.29 | +1,065.2 | 1.34 | 42.0 | -6.35 | 20.9/50.4/70.2/88.2% | 9.4% | 53 | $4,110 | $73.8k | 35 / 79% |
| RM merged instead (half per slot, as built) | 114.0 | 5.24 | +1,083.8 | 1.34 | 37.7 | -6.28 | 15.3/40.7/61.3/85.8% | 8.9% | 61 | $3,390 | $81.7k | 28 / 66% |
| RMF merged, full per slot | 114.0 | 5.24 | +1,292.3 | 1.33 | 56.1 | -7.13 | 22.1/48.7/66.3/82.2% | 15.9% | 51 | $3,881 | $39.8k | 58 / 94% |
No guard, challenge MC <=60 / 180 d, lost, median: CUR 54.8/80.0%, 19.6%, 43 d; RG7 60.7/76.8%, 23.2%, 37 d; RG8 59.6/77.7%, 22.3%, 38 d; RM 60.1/78.5%, 21.5%, 38 d; RMF 57.1/64.5%, 35.6%, 29 d.
Verdict: no swap beats the current profile overall. G7 passes faster (<=60 d +6.4 points, 6 days quicker) but loses more accounts and earns a 3-year funded median ~$29k lower.
