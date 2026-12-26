# BTC pair recheck - RESULT: do NOT add (2026-12-25)
PLAN.md frozen first; recheck.py (RES-*.json, recheck.log / recheck2.log); 2026 path path2026c.py -> PATH2026C.json. Guard model corrected (Gold Breakout pending reservation + unchecked fills) for every stream.
FTMO 1-Step $100k 0.5%, guard NEW_US2, every weekday start 2020-01-01 -> 2025-12-15, payout every 30 days.

| Run | Pass <=60 / <=180 d | Lost | Median days | 3 y funded median | 3 y mean | Funded lost 12 m | Per month alive |
|---|---|---|---|---|---|---|---|
| A current | 56.1 / 87.8% | 10.2% | 47 | $31.7k | $49.8k | 42.3% | $4,114 |
| A + Gold Breakout BTC | 49.7 / 87.1% | 7.3% | 57 | $37.3k | $58.9k | 27.0% | $3,195 |
| A + Noise Band BTC | 59.6 / 88.5% | 11.3% | 45 | $22.6k | $49.6k | 43.3% | $3,483 |
| A + both | 51.6 / 89.8% | 6.2% | 55 | $151.7k | $112.2k | 22.4% | $4,254 |
| B current, funded after 7 d | 56.1 / 87.8% | 10.2% | 47 | $28.9k | $49.3k | 42.3% | $3,878 |
| B + both, 7 d | 51.6 / 89.8% | 6.2% | 55 | $148.7k | $111.0k | 21.6% | $4,256 |
| C + both, BTC +7 d | 50.9 / 87.2% | 6.4% | 56 | **$23.9k** | $46.7k | 41.9% | $3,903 |
| C + both, BTC -7 d | 49.5 / 84.4% | 10.6% | 54 | **$31.2k** | $53.4k | 30.2% | $3,625 |
| C + both, BTC +14 d | 49.6 / 89.0% | 6.9% | 57 | **$25.5k** | $48.7k | 41.9% | $4,594 |
| D + both, BTC cost +0.065% | 49.6 / 88.5% | 6.8% | 57 | $35.7k | $57.1k | 28.6% | $3,611 |
| E current + BTC pending reservation only (diagnostic, added after A) | 47.8 / 85.7% | 10.3% | 57 | $25.5k | $43.7k | 39.3% | $4,288 |

Frozen rule: A passes (+379% median), B passes, C FAILS (all three shifts at or below current $31.7k), D passes -> NOT ADDED.
The A/B +$150k median was a timing coincidence: shifting the BTC trades by one week drops it to $24-31k. E shows the reservation alone is not the cause (it hurts: $25.5k).
Stable effects of the pair: fewer challenges lost (6-7% vs 10% in 4 of 5 runs) but slower (pass <=60 d 50-52% vs 56%; median 55-57 d vs 47).
2026 path (corrected guard, $463 fee, nothing lost): $25k net current +$17.7k / +GB +$16.4k / +NB +$21.2k / +both +$19.2k; $100k +$78.9k / +$70.4k / +$89.0k / +$80.9k.
