# BTC optimisation of Gold Breakout QL and Noise Band (2026-12-25) - NO IMPROVEMENT, keep the raw BTC settings

PLAN.md frozen first. Native MT5 Model 1, Exness BTCUSD, Aggressive package wrapper EX5s, $100k, 0.5%. Development 2020-01-01 -> 2023-12-24, validation -> 2024-12-24.
`opt.py search gb|nb` -> SEARCH-gb.json (71 configs), SEARCH-nb.json (67 configs), search.log. Objective = development R / closed DD (R). OOS not run (no version passed the gates).

## Gold Breakout QL (BTC) - REJECTED_AT_VALIDATION, walk-forward FAIL (p 0.43)
| Version | Dev trades (/month) | Dev R | Dev PF | Dev R/DD | Val trades | Val R | Val PF | Val R/DD |
|---|---|---|---|---|---|---|---|---|
| Raw (M30, flat 20:45, Together) | 690 (14.5) | +22.5 | 1.18 | 2.50 | 186 | +10.8 | 1.37 | 3.23 |
| Pick: no daily flat + 24 h entries + trend mode | 741 (15.5) | +49.9 | 1.38 | 8.66 | 196 | +8.5 | 1.25 | 2.34 |
| No daily flat + 24 h entries | 765 (16.0) | +48.5 | 1.36 | 8.22 | 202 | +11.2 | 1.32 | 3.00 |
| No daily flat + 24 h + channel 96 | 1,487 (31.1) | +73.0 | 1.28 | 8.17 | 372 | +10.4 | 1.16 | 1.82 |
Plateau 100% for all three. Walk-forward chained +24.1R (2 / 2 folds positive) but not better than blind picks.

## Noise Band (BTC) - REJECTED_AT_VALIDATION, walk-forward FAIL (p 0.35)
| Version | Dev trades (/month) | Dev R | Dev PF | Dev R/DD | Val trades | Val R | Val PF | Val R/DD |
|---|---|---|---|---|---|---|---|---|
| Raw (H1, ref 09:00 NY, checks 10-13, 2R, flat 15:55) | 197 (4.1) | +29.0 | 1.45 | 3.55 | 78 | +14.5 | 1.53 | 3.03 |
| Pick: M30 + checks 11-13 + target 1R | 187 (3.9) | +37.2 | 1.94 | 14.16 | 71 | +11.0 | 1.65 | 2.86 |
| + flat 20:00 NY | 187 (3.9) | +43.4 | 2.00 | 12.51 | 71 | +11.3 | 1.59 | 3.36 |
| M30 + checks 11-13 + flat 20:00 + trail, no target | 187 (3.9) | +53.0 | 2.22 | 11.83 | 71 | +8.5 | 1.44 | 1.70 |
Plateau 100%. The frozen pick (best development R/DD) misses the raw validation R/DD (2.86 vs 3.03); the "+ flat 20:00" neighbour would have passed (3.36) but was
not the pre-declared pick (post hoc, lead only). Walk-forward chained +16.9R (2 / 2 folds positive) but not better than blind picks.

## Decision
Keep the raw (unchanged) BTC versions of both EAs. Next step unchanged: guarded FTMO 1-Step profile sim of the raw BTC lanes (`Aggressive EAs On BTC 2026-12-25/btc_add.py sims`, stopped before it finished).
