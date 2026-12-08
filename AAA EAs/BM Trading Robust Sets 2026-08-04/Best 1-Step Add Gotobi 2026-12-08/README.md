# Best 1-Step + USDJPY Gotobi, 2026-12-08

Owner: "add the best version to profile and run ftmo sim". Research sim only: nothing built, installed or pushed.

## Method
- **Base:** Best 1-Step as built (BEST1STEP-20261204B, 12 EAs), stream INPUTS-NEWNF (2021-10-07 → 2026-10-06, weekend flat).
- **Lane:** Gotobi MAIN.
  - Source: native Model 4 on Dukascopy real ticks (`USDJPY Gotobi PLB Raw 2026-12-08/native/nw-USDJPY.duka-G_MAIN-all`).
  - Rules: sell 00:55 UTC on Gotobi days, 12-pip stop, close 01:30 UTC.
  - Commission: ASSUMED FTMO-like $2.5 per lot per side.
  - Weekend / holiday flat transform: 9 trades removed.
- **Engines:** frozen.
  - Guarded: guard3.py (FTMO 1-Step guard as Ready for FTMO, floor stop OFF, 0.5%, reinstall after rewards).
  - No guard: `Multi Firm Funded 2026-11-17/sim_crb.py`, VARIANT `_B1S12_GT`.
  - Monte Carlo: 2,000 runs guarded, 1,000 no guard. In-sample.
- **Lane result** (`LANE.json`): 349 trades, 5.8/month, 0.27/day, +78.4R after commission (+99.4R before), win 55.3%, worst trade −1.21R.
  - Daily correlation 0.001 with the profile and −0.004 with its USDJPY London.

## Profile stream (`STATS.json`)
| Window | Version | Trades | /month | /day | R | PF | Win % | Closed DD R | Worst day R |
|---|---|---|---|---|---|---|---|---|---|
| All | Base | 4,112 | 68.6 | 3.15 | +555.0 | 1.36 | 50.1 | 22.7 | −4.71 |
| All | + Gotobi | 4,461 | 74.4 | 3.42 | +633.4 | 1.38 | 50.5 | 21.1 | −4.73 |
| Dev | Base | 1,607 | 67.1 | 3.09 | +135.2 | 1.21 | 48.9 | 22.7 | −4.71 |
| Dev | + Gotobi | 1,748 | 73.0 | 3.36 | +171.7 | 1.25 | 49.7 | 20.5 | −4.73 |
| Val | Base | 829 | 68.9 | 3.17 | +110.4 | 1.35 | 48.5 | 21.4 | −4.10 |
| Val | + Gotobi | 898 | 74.7 | 3.44 | +114.7 | 1.33 | 48.3 | 21.1 | −4.10 |
| OOS | Base | 1,676 | 69.9 | 3.21 | +309.4 | 1.54 | 52.0 | 12.6 | −4.20 |
| OOS | + Gotobi | 1,815 | 75.7 | 3.48 | +347.0 | 1.56 | 52.3 | 14.1 | −4.20 |
| Last 12 months | Base | 789 | 65.8 | 3.03 | +165.6 | 1.59 | 52.2 | 11.1 | −4.20 |
| Last 12 months | + Gotobi | 859 | 71.6 | 3.29 | +173.7 | 1.58 | 52.4 | 14.0 | −4.20 |

## Guarded FTMO 1-Step, 0.5% (MC, `F1P-*.json`)
| | Pass ≤30 d | ≤60 d | ≤90 d | ≤180 d | Lost | Median days |
|---|---|---|---|---|---|---|
| Base | 13.0% | 42.6% | 66.6% | 92.3% | 2.6% | 65 |
| + Gotobi | 14.1% | 48.8% | 73.5% | 94.8% | 2.6% | 59 |

**History (all starts):**
- Pass ≤180 d: 91.9 → 92.6%.
- Pass ≤60 d: 43.5 → 48.5%.
- Dev 2021-23 lost: 12.9 → 10.2%.

## Guarded funded, 0.5%, reinstall after every reward (`F1F-*.json`)
| | $/month while alive | 3-year total median (p25 / p75) | First year | Lost by 12 / 36 months | First payout day | Trades / month |
|---|---|---|---|---|---|---|
| Base MC | $3,597 | $119.6k ($80.5k / $142.5k) | $42.1k | 11.9% / 36.0% | 33 | 59.5 |
| + Gotobi MC | $4,047 | $133.4k ($92.8k / $156.7k) | $46.7k | 12.5% / 35.1% | 31 | 64.4 |
| Base history (1 year) | $3,633 | — | $43.6k | 18.7% | 36 | 59.5 |
| + Gotobi history | $3,993 | — | $47.2k | 20.3% | 33 | 64.6 |

## No guard, multi-firm engine (MC; history first try in brackets)
| Firm / risk | Version | First try | Funded ≤60 d | Median days | $/month median | 36 months p10 |
|---|---|---|---|---|---|---|
| FTMO 1-Step 0.5% | Base | 96.1% (98.1) | 47.4% | 65 | $3,746 | $102k |
| FTMO 1-Step 0.5% | + Gotobi | 96.5% (98.1) | 54.3% | 58 | $4,314 | $121k |
| FTMO 1-Step 0.75% | Base | 66.9% (52.8) | 64.9% | 46 | $3,818 | $86k |
| FTMO 1-Step 0.75% | + Gotobi | 67.8% (60.4) | 72.2% | 43 | $4,460 | $102k |
| FTMO 2-Step 0.75% | Base | 92.0% (92.5) | 42.0% | 68 | $4,832 | $127k |
| FTMO 2-Step 0.75% | + Gotobi | 90.9% (90.6) | 52.0% | 60 | $5,596 | $154k |
| FundingPips Standard 0.75% | Base | 92.4% (90.6) | 51.1% | 60 | $4,887 | $132k |
| FundingPips Standard 0.75% | + Gotobi | 91.6% (84.9) | 59.3% | 53 | $5,631 | $155k |
| The5ers HS 0.75% | Base | 91.9% (92.5) | 41.9% | 68 | $4,828 | $127k |
| The5ers HS 0.75% | + Gotobi | 90.8% (90.6) | 51.2% | 60 | $5,601 | $154k |

**+0.05R cost per trade, MC first try / $ per month:**
- FTMO 1-Step 0.5%: 84.1 → 86.3% / $2,140 → $2,553.
- FTMO 1-Step 0.75%: 44.0 → 51.2% / $1,627 → $2,201.
- FTMO 2-Step: 75.3 → 77.3% / $2,644 → $3,200.

## Verdict
**Gotobi improves the profile.**
- It adds R in every window (dev +36R), with about zero correlation.
- Guarded 1-Step: pass ≤60 d +6 points, 6 days faster, same loss rate.
- Funded: +$450/month and +$14k over 3 years.
- No guard: first try changes by about ±1 point (noise), and income rises $570–770/month.
- The no-guard FP / 2-Step history first try is 1.9–5.7 points lower. It is small-sample (53 starts) and the MC disagrees, but it is disclosed.

**Recommendation:** build it into Best 1-Step (owner decision).

**Before building:**
1. Check the live Exness / FTMO USDJPY spread and fills at 00:55 UTC. The edge is only +2.6 pips against a 12-pip stop.
2. Build a guarded wrapper (market entry) and a no-guard wrapper (RiskSupport / CNO shim).
3. Run native parity on broker prices.

## Caveats
- In-sample.
- Gotobi prices are Dukascopy, not broker. The FTMO commission is assumed.
- The 00:55 UTC spread at a prop broker is unknown.
- The lane uses the same 0.5% R units as the profile.
- The guard was not natively tested.
