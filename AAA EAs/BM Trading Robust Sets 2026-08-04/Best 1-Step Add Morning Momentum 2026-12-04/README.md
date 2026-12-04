# Best 1-Step + Twin Continuation (2026-12-04)

Owner: "run ftmo 1-step sim with morning momentum added to best 1-step and both setups optimised too, I want to see the difference".
No new backtests. Current profile = Best 1-Step BEST1STEP-20261203 (11 EAs, Nasdaq 5M x0.75; stream INPUTS_N75_GBA). Lanes added (USTEC, 1R each, weekend /
holiday flat applied):
- **+MOM:** raw Morning Momentum, native Model 4 ledger.
- **+BOTH raw:** raw swing + momentum, one position at a time, native ledger.
- **+BOTH opt:** optimised finalist 1. It is an ENGINE ledger (no native run) and was REJECTED at validation in the optimisation study.

Engine = `Multi Firm Funded 2026-11-17/sim_crb.py`, no guard, 2021-10-07 -> 2026-10-06, MC 1,000 x 36 months + history + 0.05R cost stress.
In-sample. The engine's funded stage uses FTMO standard funded rules. Files: build.py, STREAMS.json, RESULTS.json.

## Streams (5 years)

| Profile | Trades | /month | /day | R | PF | Closed DD R | Worst day R | Dev 2021-23 R | Val R | OOS R |
|---|---|---|---|---|---|---|---|---|---|---|
| Current (11 EAs) | 3,923 | 65.4 | 3.01 | +449.6 | 1.34 | 15.9 | -3.92 | +93.2 | +103.4 | +253.1 |
| + MOM | 4,112 | 68.6 | 3.15 | +536.3 | 1.39 | 19.3 | -4.49 | +133.4 | +108.8 | +294.1 |
| + BOTH raw | 4,651 | 77.6 | 3.57 | +519.5 | 1.36 | 18.1 | -4.49 | +113.7 | +108.1 | +297.6 |
| + BOTH opt | 4,382 | 73.1 | 3.36 | +576.8 | 1.38 | 21.6 | -4.43 | +165.5 | +91.9 | +319.5 |

Lanes alone (5 years, after the weekend flat):

| Lane | Trades | /month | /day | R | Daily corr. with profile / its USTEC EAs |
|---|---|---|---|---|---|
| MOM | 189 | 3.2 | 0.14 | +86.7 | 0.23 / 0.36 |
| BOTH raw | 728 | 12.1 | 0.56 | +69.9 | 0.19 / 0.29 |
| BOTH opt | 459 | 7.7 | 0.35 | +127.2 | 0.14 / 0.25 |

## FTMO 1-Step (MC; history in brackets)

| Profile | Risk | First-try pass | Funded <= 30 / 60 / 90 d | Median days | Attempts | Funded $ / month (median) | +0.05R cost: first try / $ |
|---|---|---|---|---|---|---|---|
| Current | 0.5% | 99.2% (100%) | 1 / 31 / 61% | 79 | 1.01 | $3,006 | 88.8% / $1,538 |
| + MOM | 0.5% | 97.8% (98.1%) | 8 / 43 / 69% | 68 | 1.02 | $3,632 | 87.5% / $2,058 |
| + BOTH raw | 0.5% | 98.6% (100%) | 6 / 41 / 68% | 68 | 1.01 | $3,491 | 85.5% / $1,737 |
| + BOTH opt | 0.5% | 98.2% (100%) | 8 / 46 / 69% | 66 | 1.02 | $3,903 | 83.8% / $2,149 |
| **Current** | **0.75%** | **91.4% (98.1%)** | 17 / 58 / 81% | 54 | 1.09 | $4,427 | 61.6% / $1,770 |
| + MOM | 0.75% | 83.1% (62.3%) | 21 / 65 / 85% | 47 | 1.19 | $4,875 | 54.1% / $1,945 |
| + BOTH raw | 0.75% | 79.3% (52.8%) | 19 / 64 / 86% | 50 | 1.23 | $4,524 | 49.6% / $1,563 |
| + BOTH opt | 0.75% | 82.9% (66.0%) | 23 / 65 / 86% | 45 | 1.18 | $5,291 | 46.5% / $1,667 |
| Current | 1% | 52.2% (45.3%) | 23 / 65 / 86% | 46 | 1.75 | $3,212 | 28.1% / $1,009 |
| + MOM | 1% | 49.3% (43.4%) | 32 / 70 / 89% | 44 | 1.87 | $3,381 | 29.6% / $1,295 |
| + BOTH raw | 1% | 54.1% (50.9%) | 33 / 70 / 89% | 44 | 1.76 | $3,464 | 27.3% / $1,022 |
| + BOTH opt | 1% | 47.1% (39.6%) | 30 / 69 / 86% | 43 | 2.12 | $3,064 | 26.9% / $812 |

FTMO 2-Step (reference, MC first try / median days / $ per month):

| Risk | Current | + MOM | + BOTH raw | + BOTH opt |
|---|---|---|---|---|
| 0.5% | 99.5% / 124 d / $2,599 | 99.0% / 108 d / $3,159 | 99.4% / 110 d / $3,035 | 99.6% / 100 d / $3,449 |
| 0.75% | 96.7% / 82 d / $4,008 | 94.4% / 72 d / $4,790 | 95.7% / 72 d / $4,602 | 93.2% / 68 d / $5,059 |
| 1% | 91.6% / 65 d / $5,203 | 89.7% / 58 d / $6,121 | 88.4% / 59 d / $5,906 | 82.1% / 52 d / $6,190 |

## Reading
- Every addition is faster and earns more. At 0.75%, the median time to funded drops by 4-9 days, funded within 60 days rises from 58% to
  64-65%, and income rises by up to +$860 / month.
- But at the current challenge risk (0.75%), the first-try pass falls 8-12 points (91.4% -> 79-83%). In history it falls from 98% to 53-66%:
  the extra USTEC trades raise the worst day (-3.9R -> -4.5R) against the 3% daily limit. That FAILS the rule used for every
  earlier addition (first try within 2 points of the current profile).
- At 0.5%, all three pass the rule (97.8-98.6% vs 99.2%). They get funded 11-13 days faster (median 66-68 d vs 79 d), and funded within
  60 days rises from 31% to 41-46%. Income: +$485 to +$897 / month.
- The optimised BOTH looks best on income, but it was fitted on 2019-23, failed validation, and its dev R here (+165.5) is inflated. Treat it
  as an upper bound, not a plan.
- If one is added, the raw MOM is the evidence-backed choice. Combined with a 0.5% challenge risk, it is the change that stays inside the
  pass-rate rule.

Nothing built, installed or pushed.

## Guarded simulation, as installed by Ready for FTMO (owner: "run simulation with all guards active", 2026-12-04) - guard.py
Engines: frozen 1-Step guard model (`Prop Portfolio Selection 2026-11-03/f1_profile.py` = CalyxFTMOGuard of the 1-Step profile: floor + 2%, daily reserve / latch 2.5%,
best-day cap 4.5%, caps 4.5x / 3x, 7 entries / 3 losses a day, target gate) and, for funded, a new class on the frozen income engine with FTMO 1-Step funded rules
(3% daily, 10% EOD trailing locking at the start, reward needs best day <= 50% of the cycle profit, 90% split, every 14 days, reward resets the trailing limit).
$100k; MC 2,000 (challenge, 180 d) / 1,000 x 39 blocks (funded, ~3 y); history = weekday starts. Freeze check: engine code unchanged, 2 old FTMO-package sources changed
(FREEZE_DISCLOSURE.json). Lane rows got neutral defaults for missing fields; UK100 spec as the 11-11 study. Nasdaq x0.75 is P&L-scaled, so the guard counts Nasdaq at full risk
(slightly conservative). Not modelled: news closes +-2 min, min-lot 3x (never binds at $100k). Gold Breakout = v1.20 ledger.
Funded modes: AS_BUILT = the guard fails closed after any withdrawal (source lines 139-141) -> no entries after reward 1; REINSTALL = Ready for FTMO re-run after every reward.

Challenge, guard ON (MC; history all / dev / val / OOS pass <= 180 d):

| Profile | Risk | Pass <= 30 / 60 / 90 / 180 d | Breach | Stuck at the floor buffer (180 d) | Median days | Median trades | History |
|---|---|---|---|---|---|---|---|
| Current 11 | 0.5% | 6 / 32 / 58 / **90%** | 0% | 7% | 74 | 151 | 91 / 79 / 100 / 100% |
| Current 11 | 0.75% | 10 / 35 / 55 / **74%** | 0% | 26% | 65 | 100 | 78 / 59 / 82 / 100% |
| + MOM | 0.5% | 9 / 39 / 64 / **90%** | 0% | 9% | 68 | 140 | 92 / 82 / 100 / 100% |
| + MOM | 0.75% | 10 / 36 / 56 / **75%** | 0% | 25% | 61 | 98 | 78 / 62 / 78 / 100% |

Funded, guard ON (MC 3 y; per $100k; monthly = median while alive):

| Profile | Risk | Mode | Ends | Median first reward (day) | $ / month | 3 y total median (mean) | Trades / month (/ weekday) |
|---|---|---|---|---|---|---|---|
| Current 11 | 0.5% | AS_BUILT | 98% locked after reward 1 | $4,664 (33) | - | $4,607 ($4,996) | 59.9 (2.76) |
| Current 11 | 0.5% | REINSTALL | 48% frozen, 52% alive at 3 y, 0% breach | $4,664 (33) | $3,072 | $96,225 ($84,064) | 57.8 (2.66) |
| Current 11 | 0.75% | REINSTALL | 97% frozen (median day 222) | $6,676 (38) | $2,952 | $22,106 ($33,359) | 45.6 (2.10) |
| + MOM | 0.5% | AS_BUILT | 96% locked | $5,313 (32) | - | $5,169 ($5,386) | 61.4 (2.82) |
| + MOM | 0.5% | REINSTALL | 58% frozen (median day 877), 0% breach | $5,313 (32) | $3,405 | $94,470 ($85,533) | 59.1 (2.72) |
| + MOM | 0.75% | REINSTALL | 98% frozen (median day 205) | $6,531 (36) | $2,974 | $20,644 ($32,054) | 46.1 (2.12) |

History (365 d) REINSTALL 0.5%: current $3,136 / month, $37.6k first year; + MOM $3,410 / month, $40.9k. 85-99% of accounts had at least one reward delayed by the
50% best-day rule. In-sample, hindsight-selected roster.

Reading:
- With the guard ON, 0.5% beats 0.75% in the challenge (90% vs 74% within 180 d, 0 breaches either way): at 0.75% a quarter of accounts stall at the guard's floor
  buffer. Within 60 d they are equal (32-39% vs 35-36%). The no-guard sim (91% at 0.75%) does not describe the installed profile.
- Funded: 0.5% lasts far longer than 0.75% (3 y total ~$95k vs ~$21k median); 0.75% freezes at the buffer within ~7 months.
- MOM: challenge 0.5% slightly faster (median 68 vs 74 d, <= 60 d 39 vs 32%); funded +$330 / month while alive but freezes a little more, so the 3 y total is the same.
- AS_BUILT gives ONE reward (~$4.7k) and then no new entries: the guard needs either a re-run of Ready for FTMO after every reward, or a code change to accept withdrawals.
