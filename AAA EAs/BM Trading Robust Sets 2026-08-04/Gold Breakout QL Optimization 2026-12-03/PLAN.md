# Gold Breakout (quant_launch) optimisation: stage 5 + 6 + prop simulation (frozen 2026-12-03, before any search result)

Owner 2026-12-03: "now find the best possible version on in sample data and test in out of sample after that and run monte carlo and once all done
run the ftmo simulation on it alone for risk 0.5% 0.75% 1% 1.5% and 2% (for all props we have it)".
Raw study: `Gold Breakout QuantLaunch Raw 2026-12-03/` (RULES.md, RESULTS_STD_M4.json). MAIN passed the raw gate (5y +98.8% PF 1.34 Model 4), but the
random-direction controls matched it per trade.

## Data split (data_split.research_split('2019-01-01', '2026-11-28'))
- Development 2019-01-01 -> 2023-11-28: every search, plateau and ranking.
- Validation 2023-11-28 -> 2024-11-28: ranks the finalists (top 3 from development + plateau) and picks ONE.
- OOS 2024-11-28 -> 2026-11-28 (last two calendar years): the frozen pick runs ONCE. Label: RETROSPECTIVE, PREVIOUSLY INSPECTED (the raw study's
  6m / 1y / 3y / 5y windows showed these years; the reel's author also tuned on unknown history).
- Walk-forward (stage 5.6): robustness.rolling_folds 3 y train / 1 y test inside 2019-01-01 -> 2024-11-28; walk_forward over every evaluated config
  with its one-step neighbours, 2,000 blind runs; gate chained test total > 0 and p <= 0.10.
- Warm-up: indicators use bars from 2018 (causal).

## Engine (search tool) and parity
- Numba replay on Exness XAUUSD M1 bars exported read-only from the isolated tester (`bars/XAUUSD_m1.npy`, bid OHLC + bar spread, point 0.001,
  2018-01-02 -> 2026-11-27). Signal bars (M5 / M15 / M30 / H1) are built from M1, UTC aligned. ATR(14) = SMA of true range (MT5 iATR).
- Stop orders fill when the ask (buy) / bid (sell) reaches the level, at the level or the M1 open if it gapped through. SL / TP are priced from the
  order level and R = (level - SL distance); the stop is checked before the target inside each M1 bar, including the fill bar (conservative).
  The trail moves from the M1 high (long) / low + spread (short) AFTER that bar's exit checks, by the EA's 0.05-ATR step.
- Costs: bar spread inside the prices; commission $5.50 per lot round trip (native ledgers); swap per lot per night (21:00 UTC rollover, x3 on
  Wednesday) estimated from the raw NOFLAT native ledger, used only by hold-overnight versions.
- Parity before any search (engine raw MAIN vs native Model 4 MAIN 5y and 3y): same entry day + direction on >= 95% of native trades and total
  R within 15% (or 10 R). If parity fails the search does not start.
- Native MT5 confirms the final version: EA v1.10 with new inputs whose defaults reproduce v1.00 (default parity required), Model 4.

## Search (staged, top 3 carried per stage; every configuration counted in SEARCH_RESULTS.json)
| Stage | Dimension | Values |
|---|---|---|
| 1 | Signal timeframe (lookbacks kept in hours) | M5, M15, M30, H1 |
| 2 | Entry model | stop order at the channel extreme (raw); close beyond the channel -> market at the next bar open |
| 3 | Channel length (hours) | 12, 24, 48, 72, 105 (raw), 150, 210 |
| 4 | Direction filter lookback (hours) | none, 12, 24, 36 (raw), 72, 144 |
| 5 | Initial stop (ATR) | 1, 1.5, 2, 2.5, 3, 3.9 (raw), 5 |
| 6 | Stop management | none; breakeven at 0.5 / 1 R; ATR trail 1 / 1.5 / 2 / 2.5 (raw) / 3 immediate; ATR trail 1.5 / 2.5 from +1 R |
| 7 | Target (R of the initial stop) | none, 0.5, 0.75, 1, 1.077 (raw 4.2 / 3.9 ATR), 1.25, 1.5, 2, 2.5, 3, 4, 5, 6 |
| 8 | Session (new orders, UTC) / day close | 01-20 (raw), Asia 01-07, London 07-12, NY 12-17, London-NY 07-17, 07-20; flat 20:45 (raw) or hold overnight |
| 9 | Direction | both, long only, short only |
| 10 | Filters | none; ADX14 >= 20; ADX14 >= 25; ATR above / below its 100-bar median; daily trend (yesterday's D1 close vs D1 SMA20, trade only with it); skip Monday; skip Friday |
| 11 | Management | max 1 / 2 / 3 trades a day, unlimited (raw) |

- Score: development PF rank and R / closed-DD rank (mean of the two ranks), minimum 300 development trades (~5 a month). Never return alone.
- Plateau: each finalist's one-step neighbours (every dimension, one value either side): >= 70% profitable in development, neighbour median PF >= 1.05.
- Validation pick: best validation R / DD among plateau finalists with validation total > 0 and PF >= 1.10. If none: REJECTED_AT_VALIDATION
  (the raw MAIN stays; it is also shown on validation for reference, not as a candidate).
- OOS (once): the pick must be > 0 with PF >= 1.10; side by side with raw MAIN on every window and year.

## Stage 6 (native Model 4 ledger of the final, 2019-01-01 -> 2026-11-28)
Three-way MC (1,000 runs, seed 20261104, full sample + one-year horizon), cost stress 1x / 2x / 3x, random-entry control (200 copies) on dev / val / OOS,
best-day dependence, buy & hold per window and year, configuration count for the deflated Sharpe. If the final fails validation, OOS or MC it is
reported as rejected and the prop stage runs on it only as a labelled diagnostic (owner asked for the prop run either way).

## Prop simulation (owner: final version alone, every prop type we have)
Multi Firm Funded engine (`Multi Firm Funded 2026-11-17/sim_crb.py` copied as `sim_gb.py`, only the risk list changed to 0.5 / 0.75 / 1 / 1.5 / 2%):
FTMO_1S, FTMO_2S, FP_STD, FP_PRO, T5_HS, FN_2S25. Stream = the final native ledger 2021-10-07 -> 2026-10-06 (the engine's window), 5-minute marks from
the M1 bars, the same weekend / holiday flat transform as the Best 1-Step studies, no guard, MC 1,000 paths + historical starts, +0.05 R cost stress.
In-sample (selection used 2019-2024); prop results are not forecasts.

## Addendum 1 (2026-12-03, parity iteration, before any search)
First parity: entries 99.9% / 100% same day + side, but 5y total R -15.1% (59.8 vs 70.4 R; gate 15% / 10 R) -> FAIL. Cause: the fill bar's
conservative stop-first rule; on news minutes (12:30 UTC) the M1 range exceeds the 3.9-ATR stop and the engine stopped trades that real ticks
carried to the target (5 trades = -7.7 R). Change: the fill bar follows the MT5 OHLC path (bull bar O-L-H-C, bear bar O-H-L-C; target checked
first after the fill when the path reaches it first); later bars stay stop-first. Parity is re-run with the same gate.

## Addendum 2 (2026-12-03, owner after seeing the pick): prop stage on A and C
Owner: "run the prop on A and C both". A = the frozen pick (native PICK ledger). C = the raw reel version (v1.10 defaults = v1.00, native Model 4
2019-01-01 -> 2026-11-28, run RAW). Same engine, stream rules and risks for both. B (pick settings, both sides) was not OOS-tested and is not simulated.
