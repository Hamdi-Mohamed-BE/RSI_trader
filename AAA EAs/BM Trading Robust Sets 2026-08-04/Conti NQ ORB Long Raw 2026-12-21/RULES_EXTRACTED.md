# Rules extracted from tjwA25Hi2qs (Chart Fanatics x Matteo Conti, "ChatGPT ORB", NQ) - 2026-12-21, NOT TESTED yet
Source idea: "Market Intraday Momentum" paper (first 30 minutes predict the rest of the day). Built live in MultiCharts on NQ 5-minute Rithmic data (Chicago clock).

| Item | Rule (transcript time) |
|---|---|
| Market / timeframe | NQ futures, 5-minute bars (00:47, 06:39) |
| Opening range | 09:30-10:00 New York = 08:30-09:00 Chicago, first six 5-min bars (06:08-07:14) |
| Entry | LONG when a 5-min bar CLOSES above the range high, after 10:00 NY; max 1 trade a day (08:17, 09:49, 18:00) |
| Direction | Long only; a mirrored short leg was added later and did NOT help (19:53, 77:26) |
| Stop | Low of the opening range (09:56, 32:52) |
| Target (original) | 1R (1:1) (10:01) |
| Time exit (original) | 15:00 NY = 14:00 Chicago (10:13) |
| Size | 1 contract (10:27) |
| In-sample "optimised" | exit time tested 11:00-15:30 Chicago in 30-min steps -> 15:30 Chicago (16:30 NY, said "4:30 Eastern"); target 0.75R (55:41, 61:41) |
| Split | in-sample = data before 2025-01-01; out-of-sample 2025-01-01 -> 2026-10 (09:30, 62:30) |
| His numbers | in-sample avg trade ~$150, PF 1.23, win 61.2%; OOS avg trade ~$207 (rest of OOS table not read out) |
Not stated: last entry time (assumed: any bar until the time exit), data start, costs / slippage used.
Related evidence: Fabio NY ORB Raw 2026-12-02 (same range, first M5 close, stop at opposite edge, 1R, both sides) USTEC 2019-26: longs +22.6R, shorts -22.6R.
