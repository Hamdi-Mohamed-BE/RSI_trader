# Best 1-Step + Relative Strength (2026-12-05) - NOT added

Profile as built (BEST1STEP-20261204B, Ready for FTMO, 0.5%, floor OFF, withdrawals accepted) vs + raw RS MAIN lane (build.py; 720 trades, 12/month, 0.55/day,
+61.2R, daily corr 0.31 with the profile / 0.35 with its USTEC EAs). In-sample replay, frozen engines.
Stream (STATS.json): +555 -> +616R, PF 1.36 -> 1.35, closed DD 22.7 -> 25.2R, worst day -4.71 -> -5.71R.

| Test | Current 12 EAs | + Relative Strength |
|---|---|---|
| Guarded 1-Step 0.5% MC pass <= 30 / 60 / 90 / 180 d | 13.0 / 42.6 / 66.6 / 92.3% | 13.4 / 43.4 / 65.5 / 90.8% |
| Guarded challenge accounts lost / median days | 2.6% / 65 | 4.5% / 61 |
| Guarded funded 0.5% $/month (median) / 3 y total / lost by 36 m | $3,597 / $119.6k / 36% | $3,585 / $105.1k / 53% |
| No guard 1-Step 0.5% first try / funded <= 60 d / $ month | 96.1% / 47% / $3,746 | 93.8% / 53% / $4,140 |
| No guard 1-Step 0.75% first try | 66.9% | 57.0% |
| No guard 2-Step 0.75% first try / $ month | 92.0% / $4,832 | 87.8% / $5,317 |

Verdict: not added (more lost accounts, lower guarded funded total). Nothing installed or pushed.
