# USTEC-only profile (2026-12-05) - worse than Best 1-Step on every test

U4 = Nasdaq 5M, Overnight Bias ORB, Selective V3, Morning Momentum (the profile's USTEC EAs); U5 = + Relative Strength; U8 = + Noise Area, Noise Band,
Turnaround Tuesday USTEC (build.py; NB/TT lanes given guard fields: stop = open -/+ unit_risk). In-sample replay, frozen engines. STATS.json has daily correlations (0.2-0.5).

| Profile | Trades | /month | /day | R | PF | Closed DD | Worst day | Guarded 1-Step 0.5% pass <=60 / 180 d, lost | Guarded funded $/m, 3 y, lost 36 m | No guard 1-Step 0.5% first try / $ m |
|---|---|---|---|---|---|---|---|---|---|---|
| Current 12 EAs | 4,112 | 68.6 | 3.15 | +555 | 1.36 | 22.7R | -4.7R | 42.6 / 92.3%, 2.6% | $3,597, $119.6k, 36% | 96.1% / $3,746 |
| U4 | 2,051 | 34.2 | 1.57 | +267 | 1.29 | 23.0R | -4.1R | 19.5 / 67.5%, 9.1% | $1,883, $44.6k, 64% | 84.8% / $1,636 |
| U5 | 2,771 | 46.2 | 2.13 | +328 | 1.28 | 30.0R | -5.1R | 23.9 / 72.4%, 10.7% | $2,113, $39.4k, 76% | 79.4% / $2,022 |
| U8 | 4,773 | 79.6 | 3.66 | +441 | 1.27 | 34.9R | -6.3R | 23.6 / 70.4%, 13.2% | $2,048, $30.8k, 83% | 65.5% / $2,351 |

Nothing built or installed.
