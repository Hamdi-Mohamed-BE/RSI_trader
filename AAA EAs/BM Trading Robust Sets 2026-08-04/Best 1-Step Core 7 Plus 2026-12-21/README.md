# Profile idea "Core 7 + G7 + TT" (saved 2026-12-21, owner: "save this profile we come back for it next")

Best 1-Step minus the five EAs under 30R over 2019-26 (Selective ORB V3, XAU RSI VWAP, 3WG breakout, EMA3, ORB VP VC) = 7 kept (Nasdaq 5M, USDJPY London,
Overnight Bias ORB, Gold Breakout QL, Morning Momentum, USDJPY Gotobi, Nasdaq Efficiency Breakout) + USDJPY Breakout NYC (G7, full 0.5%) + Turnaround Tuesday DE40 (G10).
Research sim only (study.py; frozen engines of Best 1-Step 13 Since 2019; in-sample). NOT built: TT has no stop (guarded build refuses positions without SL), G7 needs
the merged-EA live wrapper (merged_ng.py kept). Variants C7 / C7TT / C7MGTT in the same folder.

| 2019-07-16 -> 2026-12-14 | Trades | /month | /day | R | PF | Closed DD | Worst day |
|---|---|---|---|---|---|---|---|
| Current 12 | 7,246 | 81.5 | 3.75 | +983.5 | 1.35 | 41.9R | -5.81R |
| Core 7 + G7 + TT | 7,941 | 89.2 | 4.10 | +1,178.5 | 1.36 | 31.4R | -5.86R |
| Last 2 years current / new | 1,920 / 2,103 | 80.2 / 87.9 | 3.69 / 4.04 | +372.6 / +409.3 | 1.54 / 1.50 | 20.1 / 26.0R | -5.03 / -5.86R |

FTMO 1-Step $100k 0.5% per EA (MC pass <=30/60/90/180 d, lost, median d; last-2-years history pass <=180 / lost):
- Guard: current 20.0/48.6/69.6/88.7%, 7.9%, 54 d (100% / 0%); new 22.2/52.1/69.9/84.6%, 14.1%, 50 d (86.6% / 13.5%).
- No guard: current 27.0/55.0/71.0/80.3%, 19.2%, 40 d (96.2% / 3.8%); new 30.9/60.8/73.0/79.0%, 21.0%, 37 d (72.8% / 27.2%).

## Funded (finished 2026-12-21, guarded REINSTALL, MC): $/month while alive / 3 y median / lost 12 m / 36 m
- CUR (current 12): $3,868 / $84.7k / 31% / 69%
- C7: $3,801 / $59.2k / 40% / 82%
- C7TT: $3,820 / $46.3k / 51% / 90%
- C7G7TT: $4,135 / $46.0k / 54% / 93%
- C7MGTT: $3,412 / $64.2k / 34% / 76%
