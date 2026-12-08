# Best 1-Step + Noise Area (2026-12-05) - NOT ADDED

Owner: "let's try to add to profile with all rules and guards and see how it effects the stats and ftmo pass rate etc".
Profile AS BUILT = Best 1-Step BEST1STEP-20261204B / Ready for FTMO: 12 EAs, every EA 0.5%, Nasdaq factor 1, guard floor buffer OFF,
withdrawals accepted (stream INPUTS-NEWNF from `Best 1-Step Add Morning Momentum 2026-12-04/guard2.py`, weekend / holiday flat applied).
Lane = Noise Area paper rules on USTEC (`Noise Area Paper Raw 2026-12-04/`, native ledger nw-USTEC-PAPER-all). No new native runs.

**Assumption (needed by the guard, declared before the sims):** the paper has no stop. Each trade gets a protective stop at the OPPOSITE noise band
at the entry check (the paper's own reversal level), recomputed from M1 bars with the EA's definitions (0 signal mismatches over 1,511 entries).
The stop is touched before the native exit on 7 trades only, which then close at the stop. The stop sits at a median 1.67% of price (p10 0.93%, p90 2.97%),
so 0.5% risk = about 0.3x notional (paper: 1x). Sizing = guard per-entry risk, NOT the paper's notional or vol target. This is a replay, not a native run of a stopped EA.
Files: build.py (LANE.json, INPUTS-NA.json), stats.py (STATS.json), guard3.py (F1P-*, F1F-*), nog.sh (no-guard sim_crb, TYPES_B1S12[_NA] in Multi Firm Funded).
Engines frozen; current-profile challenge result reproduces the 2026-12-04 run exactly. In-sample (Noise Area was viewed on these years), no news closes modelled.

## Streams (2021-10-07 -> 2026-10-06, R = each trade's stop)

| Profile | Trades | /month | /day | R | PF | Win | Closed DD | Worst day | Dev R | Val R | OOS R | Last 12 m R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current 12 EAs | 4,112 | 68.6 | 3.15 | +555.0 | 1.36 | 50.1% | 22.7R | -4.71R | +135.2 | +110.4 | +309.4 | +165.6 |
| + Noise Area | 5,195 | 86.6 | 3.99 | +576.1 | 1.35 | 48.1% | 24.8R | -5.03R | +145.1 | +112.2 | +318.8 | +171.7 |

Lane alone: 1,083 trades (18.1/month, 0.83/day) after the holiday flat (9 removed, 7 cut), +21.1R, win 40.6%; daily corr 0.33 with the profile, 0.37 with its USTEC EAs.

## Guarded FTMO 1-Step, 0.5% (as built), $100k

Challenge (MC 2,000 paths; 180-day horizon):

| Profile | Pass <= 30 d | <= 60 d | <= 90 d | <= 180 d | Lose account | Median days | Median trades |
|---|---|---|---|---|---|---|---|
| Current | 13.0% | 42.6% | 66.6% | 92.3% | 2.6% | 65 | 136 |
| + Noise Area | 10.3% | 39.4% | 62.6% | 90.2% | 3.2% | 67.5 | 164 |

History starts (pass <= 60 d / <= 180 d / lose / median days): current dev 2021-23 30.5 / 81.8 / 12.9% / 78, val 48.3 / 100 / 0 / 63, OOS 57.6 / 100 / 0 / 53;
+NA dev 28.8 / 80.8 / 3.5% / 80, val 24.5 / 100 / 0 / 82, OOS 59.4 / 100 / 0 / 52. All: 43.5 -> 38.1% within 60 d, 5.7 -> 1.5% lost.

Funded (guard re-based after each reward, MC 36 months):

| Profile | $ / month while alive (median) | 3-year total median | First-year median | Lost within 36 m | First reward day (median) |
|---|---|---|---|---|---|
| Current | $3,597 | $119.6k | $42.1k | 36.0% | 33 |
| + Noise Area | $3,316 | $109.6k | $38.5k | 37.1% | 38 |

History (365-day starts): current $3,633/month, lost 18.7%; +NA $3,162/month, lost 13.2%.

## No-guard reference (sim_crb, MC first try / median days / $ per month / +0.05R cost first try)

| Firm @ risk | Current | + Noise Area |
|---|---|---|
| FTMO 1-Step 0.5% | 96.1% / 65 d / $3,746 / 84.1% | 95.7% / 61 d / $3,855 / 76.1% |
| FTMO 1-Step 0.75% | 66.9% / 46 d / $3,818 / 44.0% | 62.5% / 46 d / $3,584 / 38.6% |
| FTMO 2-Step 0.75% | 92.0% / 68 d / $4,832 / 75.3% | 90.5% / 67 d / $4,956 / 66.9% |

## Reading
- With the guard's stop sizing, Noise Area is a small lane (+21R in 5 years) that is correlated with the profile's Nasdaq EAs.
- It lowers the guarded pass rate (-2 to -4 points), is slower (+2.5 days median), and cuts funded income by about $280 / month (-$10k over 3 years).
  Extra entries compete for the guard's daily entry and open-risk caps, and it is more cost-sensitive (+0.05R: first try -4 to -8 points).
- Only positive: fewer lost accounts in the history starts (2021-23). That is not enough to offset the rest.
- Decision rule used for earlier additions (first try within 2 points, income not lower): FAILS. Not added to any BAT.
