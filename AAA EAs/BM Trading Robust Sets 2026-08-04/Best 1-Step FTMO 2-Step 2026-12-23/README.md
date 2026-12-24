# Current Best 1-Step profile (12 EAs) on an FTMO 2-Step account (2026-12-23)
study.py (rules in its docstring), RESULTS.json. No guard (the installed guard is a 1-Step guard), $100k, fixed % per trade, 2020-01-01 -> 2026-12-15, MC 2,000 28-day blocks,
history = every calendar day start. First challenge attempt only; funded = 3 years, reward every 30 days, profit withdrawn, until breach. In-sample.
Stream: 6,727 trades, 80.7/month, 3.71/day, +1,016.8R, PF 1.39, worst day -5.87R (intraday equity).

| Risk | Pass <=30/60/90/180/365 d (MC) | Lost (MC / hist) | Median days (MC / hist) | 2020-23 / 2024 / 2025-26 starts pass, lost | Funded $/month (median) | 30-day payout median / first | 3-y total median (p25-p75) | Funded lost 12 / 36 m |
|---|---|---|---|---|---|---|---|---|
| 0.5% | 9.0/36.4/57.6/83.0/87.0% | 12.8 / 10.9% | 70 / 75 | 85.9/14.1, 94.5/5.5, 96.4/3.6% | $4,967 | $5,683 / $6,513 | $93.4k ($34.6k-172.1k) | 36.6 / 74.3% |
| 0.75% | 22.2/55.6/68.0/75.9/76.1% | 23.9 / 28.4% | 42 / 42 | 66.0/34.0, 78.7/21.3, 86.8/13.2% | $7,270 | $8,652 / $9,874 | $53.7k ($17.2k-116.6k) | 70.4 / 97.6% |
| 1% | 35.9/58.6/62.9/64.3/64.3% | 35.7 / 44.8% | 29 / 28 | 50.7/49.3, 54.6/45.4, 73.7/26.3% | $8,308 | $11,689 / $13,569 | $25.6k ($0-63.4k) | 95.2 / 100% |

## 2-Step GUARD (engine.py, search.py, search_fu3.py, final.py; PLAN.md + Addenda 1-2; FINAL.json, first funded pick in FINAL_first.json)
Separate guard for FTMO 2-Step (NOT the 1-Step guard). Trade-level engine, parity with the daily-row engine checked (parity.py). Searched on 2020-23 starts; MC 2,000.
Challenge guards: 0.5% = open risk cap 2.5% + close all at target; 0.75% = same; 1% = same + daily reserve 4% + hard daily stop 3.5%.
Funded guards: 0.4% = daily reserve 3% (best 3-y); 0.5% = open risk cap 2.5%; 0.75% = no rule helps (= no guard); 1% = cap 4% + hard daily stop 3.5%.
| Challenge MC | <=30/60/90/180 d | lost | median d | hist dev / val / oos pass <=180, lost |
|---|---|---|---|---|
| guard 0.5% | 12.2/40.5/60.0/81.9% | 9.2% | 63 | 74.5/12.5, 95.4/0.8, 89.7/0.0 |
| no guard 0.5% | 5.7/31.0/50.3/76.8% | 10.4% | 73 | 71.6/14.2, 89.6/1.1, 91.7/0.0 |
| guard 0.75% | 14.0/42.1/53.1/62.8% | 21.4% | 48 | 65.8/25.7, 69.1/14.5, 77.6/14.1 |
| no guard 0.75% | 10.7/40.7/52.1/59.9% | 24.9% | 48 | |
| guard 1% | 13.0/37.4/49.7/58.0% | 24.3% | 50 | 53.7/33.3, 63.7/15.3, 88.8/5.2 |
| no guard 1% | 14.3/34.0/38.1/39.4% | 35.5% | 35 | |
| Funded MC $100k | $/month alive | 30-d payout | 3-y median (p25-p75) | first year | lost 12/36 m |
|---|---|---|---|---|---|
| guard 0.4% (Dr 3%) | $4,025 | $4,508 | $126.8k (64.2-159.2k) | $46.1k | 17.5/44.8% |
| guard 0.5% (Oc 2.5%) | $4,986 | $5,555 | $115.6k (43.4-182.0k) | $54.0k | 29.9/65.9% |
| no guard 0.5% | $5,040 | $5,668 | $109.9k | $54.7k | 32.1/68.7% |
| 0.75% (guard = none) | $7,296 | $8,652 | $54.0k | $53.6k | 70.3/97.3% |
| guard 1% | $8,832 | $11,043 | $45.0k | $45.0k | 83.2/99.4% |
| no guard 1% | $7,049 | $11,733 | $19.4k | $19.4k | 97.6/100% |
Recommended: challenge guard 0.5%, funded guard 0.4% (+daily reserve 3%). Still behind the 1-Step guard profile for passing (90.1% <=180 d, lost 7.1%, 57 d). Not built (no MQL5 guard yet).
