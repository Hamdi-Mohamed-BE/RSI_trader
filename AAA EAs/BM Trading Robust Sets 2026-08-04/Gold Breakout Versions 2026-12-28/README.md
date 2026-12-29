# Gold Breakout Versions 2026-12-28

Owner: "do we have the best version of gold breakout?", then "keep current version as it, just try different timing settings".
Data: FTMO gold (XAUUSD.ftm2, FTMO swaps) 2020-01-01 -> 2026-12-14, 2021 replaced by Dukascopy gold (FTMO 2021 gold has price spikes), FTMO $6/lot RT, weekend / holiday flat,
native Model 1, $100k, 0.5%, installed package EX5, inputs only. gbv.py (runs) -> stats.py (STATS.json, STATS_TIMING.json, graphs/VERSIONS.png) -> sims.py gbv (STEPS.json).

## Versions (alone, all 2020-2026)
| Version | Trades (/month) | R | PF | Max DD | dev / val / OOS R |
|---|---|---|---|---|---|
| TOG installed (both stops together) | 1,051 (12.6) | +90.9 | 1.49 | 7.3 | +45.7 / +13.9 / +31.3 |
| LONG long only + D1 (pipeline pick) | 553 (6.6) | +61.0 | 1.68 | 4.3 | +31.2 / +11.6 / +18.2 |
| BOTH sides + direction + D1 | 877 (10.5) | +86.6 | 1.58 | 8.8 | +42.4 / +10.5 / +33.7 |
| DIR sides + direction | 1,042 (12.5) | +87.4 | 1.49 | 7.5 | +43.2 / +11.6 / +32.5 |
| REEL raw reel | 1,473 (17.7) | +99.1 | 1.31 | 14.3 | +38.1 / +18.8 / +42.2 |

Inside the FTMO 1-Step profiles (guard ON, 0.5%, weekday starts 2022-2025; TOG = STEPS S5 exactly): Steady 12 all 100% pass / 0% lost, 3 y median $184.8k-$191.5k;
Current 12 pass 91.9-92.4%, 3 y median $18.8k-$25.6k. Differences are small; no version is clearly better.

## Timing (PLAN_TIMING.md frozen first; one change at a time on the installed version)
No change passes the rule (dev R and R/DD higher AND validation not lower). Closest: M0 (no day cap; dev +46.9 / 6.42 vs +45.7 / 6.26, val +13.8 / 3.29 vs +13.9 / 3.31 = same trades
almost) and M2 (dev +48.7, val R/DD 2.74). Later first hour (03 / 06 / 08 UTC) lowers DD but loses R, mostly out of sample; last entry 12:00 UTC collapses (+37.2R, val -1.7R);
earlier daily flat (16:45 / 18:45) loses 10-12R. Keep the installed timing (01:00-20:00 UTC, 3/day, flat 20:45 UTC).
