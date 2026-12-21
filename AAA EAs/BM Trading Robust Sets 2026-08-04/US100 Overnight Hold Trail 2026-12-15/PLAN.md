# Exit optimisation with dev / validation / OOS (frozen 2026-12-15, before any run of opt.py)

Owner: "find the best trailing option or just holding option over some development period and test on OOS data; R based trailing or ATR based or
whatever for all of these if we hold them overnight".

## Scope / data
Same five US100 EAs, same native entries and same replay engine as RULES.md (production parity already PASS). Only the exit changes.
Split (`data_split.py` convention, by entry time): dev 2019-07-16 -> 2023-12-15, validation 2023-12-15 -> 2024-12-15, OOS 2024-12-15 -> 2026-12-15.
DISCLOSURE: the OOS (and validation) years are NOT pristine: the first screen (SCREEN.json, same day) already showed all periods for 60 variants per EA,
and the EAs were added to the profile knowing those years. OOS here = a held-back check of the dev pick, not untouched evidence.

## Search space per EA (every combination)
- HOLD: DAY (production flat time) or ON (no daily flat; flat at the EA's flat time on Friday and before any break > 6 h; FTMO-compatible) with a time cap
  of 1, 3 or 10 calendar days, and CARRY = SKIP (new signal ignored while open) or REPLACE (close the open trade, take the new one). 7 hold states.
- TARGET (R multiples of the initial stop): 1, 1.5, 2, 3, 5, none, plus the production target where it differs (RS ~1.67R, SEL 0.5R; ONB production = 3R).
- BREAK-EVEN: off / stop to entry at +1R.
- TRAIL: none; R trail distance 0.5 / 1 / 1.5 / 2 / 3 R; ATR(14) M15 trail 1.5 / 2 / 3 / 4 / 6 x ATR; ATR(14) H1 trail 1 / 1.5 / 2 / 3 / 4 x ATR;
  each trail starts at +0 / +0.5 / +1 / +2 R. ATR = Wilder ATR of the last completed bar (M1 bid bars resampled).
- Costs as RULES.md (native commission, long swap 6.204 pts / night, Friday x3, short exits at ask).

## Selection (dev only)
- Score = dev total R / dev closed-trade max drawdown (R, by close time). Eligible: dev trades >= 70% of production's dev trades, dev R > 0.
- Plateau: neighbours = configs differing in exactly one setting by one step (ordinal settings) or any value (categorical: carry, BE, trail type).
  Pick = the highest-scoring eligible config whose neighbour median score >= 80% of its own score and >= 70% of neighbours with dev R > 0.
- Two picks per EA: BEST (any hold) and BEST OVERNIGHT (ON states only).
## Validation gate (then OOS once)
A pick PASSES validation if val R > 0 and val R/DD >= production's val R/DD. A pick that fails is REJECTED (keep production). OOS (2024-12-15 ->) is reported
once for production and both picks after the decision, as a diagnostic. Every table: trades, trades/month, trades/day. In-sample replay, not native MT5.
