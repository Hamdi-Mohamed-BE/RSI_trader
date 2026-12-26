# Real-edge profile vs current Best 1-Step (2026-12-25) - RESULT: keep the current profile
build.py (INPUTS-EDGE8/9.json, STREAMS.json), edge_sim.py (= BTC Pair Recheck engine: corrected guard + Gold Breakout pending reservation + G7 pending reservation, pair counted once ASSUMED),
RES-*.json, stats.py -> STATS.json, path2026e.py -> PATH2026_EDGE.json. FTMO 1-Step $100k 0.5%, guard NEW_US2, every weekday start 2020-01-01 -> 2025-12-15, payout every 30 days.
EDGE8 = USDJPY London, Overnight Bias ORB, Morning Momentum, Gotobi, Nasdaq Efficiency Breakout, Relative Strength, Noise Band QL2, USDJPY G7 (NYC box). EDGE9 = EDGE8 + Gold Breakout QL A.
Roster chosen with hindsight on 2020-26 data (in-sample). Current = 12-EA Best 1-Step (RES from BTC Pair Recheck A_CUR, same engine).

Stream (closed R, 2020-01 -> 2026-12-15): CUR 6,727 trades (80.6/month) +1,033R PF 1.42 DD 44.6R worst day -6.19R; EDGE8 6,733 (80.6) +1,114R PF 1.38 DD 44.0R worst -7.15R;
EDGE9 7,783 (93.2) +1,207R PF 1.39 DD 39.4R worst -7.15R.

| | Current | EDGE8 | EDGE9 | EDGE9 funded +7 d | EDGE9 gold +7 d | EDGE9 gold -7 d |
|---|---|---|---|---|---|---|
| Pass <=60 / <=180 d (all starts) | 56.1 / 87.8% | 57.4 / 79.8% | 64.9 / 88.5% | 64.9 / 88.5% | 64.6 / 90.5% | 61.4 / 86.0% |
| Challenges lost | 10.2% | 19.7% | 11.0% | 11.0% | 8.6% | 14.0% |
| Median days to pass | 47 | 40 | 42 | 42 | 43 | 41 |
| 3 y funded median / mean | $31.7k / $49.8k | $25.9k / $49.6k | $104.5k / $84.6k | $108.7k / $86.3k | $61.5k / $68.0k | $90.7k / $80.5k |
| Per month alive (median) | $4,114 | $6,911 | $5,599 | $6,038 | $5,769 | $5,273 |
| 2024-25 starts: pass <=180 / lost / funded lost 12 m | 97.5 / 2.5 / 0.0% | 81.8 / 18.2 / 92.8% | 82.5 / 17.5 / 85.3% | | | |
| 2026 path $100k net (fee $463 each) | +$78.9k (1 fee, never lost) | +$37.0k (lost 05-29, 2 fees) | +$51.0k (lost 05-29, 2 fees) | | | |
| 2026 path $25k net | +$17.7k | +$8.5k | +$11.8k | | | |

Verdict: EDGE9 wins on 2020-23 starts (and the timing shifts), but is clearly WORSE on recent starts (2024-25: 17.5% of challenges lost vs 2.5%, 85% of funded accounts lost
within 12 months vs 0%) and loses the funded account in 2026 (net $51.0k vs $78.9k). Five Nasdaq NY-open EAs + three USDJPY EAs cluster their losses (worst day -7.15R vs -6.19R).
EDGE8 (no gold) is worse everywhere. Keep the current 12-EA profile. Nothing built.
