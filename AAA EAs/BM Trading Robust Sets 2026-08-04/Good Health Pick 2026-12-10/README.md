# Good Health best pick (2026-12-10)

Owner: "can you build profile with them?? the best in your pov?" Research only. Nothing was built, installed or pushed.

## Rule
The rule was frozen in `pick.py` before any result was seen (the same idea as Core 8). The periods are:
- dev: 2021-12-09 → 2023-11-28
- val: 2023-11-28 → 2024-11-28
- OOS: 2024-11-28 → 2026-11-28

An EA is kept only if it meets all three conditions in each period: total R > 0, PF ≥ 1.15, and at least 10 trades.

**Result: 12 of the 31 Good-health EAs are kept.**
- BTC POC Fibonacci
- EMA3
- Gold Breakout QL A
- Morning Momentum
- Nasdaq 5M
- Nasdaq Efficiency Breakout
- Noise Band WIDE
- ORB Volume Profile
- Overnight Bias ORB
- Relative Strength
- US100 Month End Flow
- XAU Elliott Wave

Per-EA period numbers are in `PICK.json`.

## Activity

| Set | EAs | Trades | /month | /day | Total R | Worst day |
|---|---|---|---|---|---|---|
| PICK | 12 | 5,230 | 87.7 | 2.88 | +952 | −8.4R |
| GOOD (all) | 31 | 10,479 | 175.7 | 5.77 | +1,616 | −16.9R |
| B1S (Best 1-Step) | 13 | 5,094 | 85.4 | 2.81 | +1,007 | −7.4R |

## FTMO, $100k, MC
The engine is a frozen copy of the `FTMO Good Health 2026-12-09` engine: closed trades only, no guard. The figures are optimistic.

**FTMO 1-Step**

| Set | Risk | First try | Funded ≤ 60 d | Median days | $/month | Funded lost / 36 m |
|---|---|---|---|---|---|---|
| PICK | 0.25% | 96.9% | 39.3% | 73 | $3,116 | 0.4 |
| PICK | 0.4% | 84.5% | 60.3% | 51 | $4,661 | 2.6 |
| PICK | 0.5% | 68.8% | 65.3% | 44 | $4,443 | 6.5 |
| B1S | 0.4% | 98.6% | 64.4% | 51 | $5,389 | 0.3 |
| B1S | 0.5% | 90.4% | 72.9% | 39 | $6,162 | 2.6 |
| GOOD | 0.25% | 93.6% | 68.8% | 43 | $5,236 | 1.8 |

**FTMO 2-Step**

| Set | Risk | First try | $/month |
|---|---|---|---|
| PICK | 0.75% | 67.0% | $6,894 |
| B1S | 0.75% | 86.1% | $8,416 |

## Verdict
The pick is worse than Best 1-Step at every comparable risk level. The cause is mainly a deeper worst day (two extra Nasdaq lanes, Noise Band and Relative Strength, add to the Nasdaq-heavy days).

No new profile was built. **Best 1-Step remains the recommended profile.** If the owner wants these 12 anyway, the Good Health BATs can install them with `-SkipEAs` (see the reply / CLAUDE.md).

## Caveats
- The 31 EAs were chosen by recent health, so the selection uses hindsight.
- The OOS period has been viewed before.
- The results are in-sample.
