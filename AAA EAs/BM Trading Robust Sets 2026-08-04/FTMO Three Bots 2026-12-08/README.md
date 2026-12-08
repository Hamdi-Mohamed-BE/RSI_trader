# FTMO 1-Step with only ONB + Morning Momentum + Gold Breakout QL A (2026-12-08)

Owner: "run the same 3 bots on ftmo". Research only; nothing installed.

**Setup:**
- Same engine and guard as `Best 1-Step Add Morning Momentum 2026-12-04/guard2.py`, i.e. the FTMO 1-Step guard as built: floor buffer OFF, withdrawals accepted (REINSTALL).
- Stream: its INPUTS-NEWNF.json filtered to the 3 EAs. These are CFD native ledgers 2021-10-07 → 2026-10-06 with weekend flat; 1,155 trades, about 18 per month.
- Account $100k; MC = 2,000 paths.

| Risk / trade | Challenge MC pass ≤60 / ≤90 / ≤180 d | MC breach | Median days | Funded median $/month (MC) | Funded 36 m total (median) | Funded lost by 36 m |
|---|---|---|---|---|---|---|
| 0.50% | 7.0 / 17.8 / 54.3% | 0.1% | 112 | $1,476 | $52.8k | 1.8% |
| 0.75% | 19.7 / 37.6 / 75.3% | 2.1% | 92 | $2,292 | $79.2k | 19.3% |
| 1.00% | 27.7 / 47.5 / 80.5% | 4.8% | 80 | $2,639 | $80.6k | 45.4% |

**Full Best 1-Step profile (12 EAs) at 0.5%, same engine, for comparison:**
- MC pass ≤60 / ≤180 d: 42.6 / 92.3%; median 65 d.
- Funded about $3,600 / month; 36 m about $120k.

**Futures equivalent** (`Ava Gold Topstep 2026-12-07/`): 3 bots at 1 micro on a $50k account, about $500 / month (Topstep / IQ Flex).

Files: run.py, F1P-3B-*.json (challenge), F1F-3B-*-REINSTALL.json (funded).
