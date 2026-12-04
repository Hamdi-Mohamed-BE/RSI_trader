# Twin Continuation optimisation, stage 5 + 6 (frozen 2026-12-04, before any search result)

Owner 2026-12-04: "optimise morning momentum with the full pipeline and both setups ... find the best stop (ATR, %, points etc), best trailing
and so on. Focus on improving the both setups first, it has more trades."
Raw study: `Twin Continuation Raw 2026-12-04/` (REPORT.md). BOTH failed the raw gate only on validation (-0.2R). MOM passed.
SWING alone failed; optimising it inside BOTH is an owner-approved EXPLORATORY OVERRIDE for the swing half (disclosed).

Two tracks, in this order:
- **Track A: BOTH** (Swing Breakout + Morning Momentum together; the owner's priority).
- **Track B: MOM only.** The same momentum search with the momentum-only ledger as the score.

## Data split (data_split.py, study end 2026-11-28 exclusive = tester data end; same as the raw study)
- **Development:** 2019-07-16 -> 2023-11-28. All searches and plateau checks.
- **Validation:** 2023-11-28 -> 2024-11-28. Ranks the top 3 finalists of each track and picks ONE.
- **OOS:** 2024-11-28 -> 2026-11-28. The frozen pick is evaluated ONCE.
  - Label: RETROSPECTIVE, PREVIOUSLY INSPECTED (the raw study showed these years).
- **Walk-forward (stage 5):** robustness.rolling_folds / walk_forward, 3 y train / 1 y test inside 2019-07-16 -> 2024-11-28 only, over the
  final stage's grid. 2,000 blind runs; gate p <= 0.10 and chained total > 0.

## Engine (search tool) and parity
- Python + numba replay on the exported Exness USTEC M1 bars (read-only export reused from `Index IBS Frequency Raw 2026-12-03/bars/USTEC_m1.npy`).
  - Clock as in the EA: CT = UTC-6 / UTC-5 (US DST).
  - Swing: 6 h blocks from 17:00 CT, swing levels re-armed every M15 close, triggered when the M1 high (+ spread for buys) reaches the level.
  - Momentum: oscillator on M10 (or the tested timeframe) built from M1; entry at the next bar open.
  - Exits checked inside each M1 bar: stop first, then target, then trail (conservative).
  - Bid prices plus a fixed round-trip fill cost in points, calibrated on the native raw BOTH ledger and checked on SWING and MOM.
- Parity before any search (engine raw vs native Model 4 BOTH / SWING / MOM):
  - Same entry minute (+-2 min) and direction on >= 90% of native trades.
  - Total R within 15% (or 10R) of native.
  - If parity fails, the engine is fixed before searching; the search never runs on a failed engine.
- Native MT5 confirms the final picks with EA v1.10 (new inputs default to the raw v1.00 behaviour; v1.10 defaults must reproduce v1.00 trade for trade).

## Search (staged; top 3 carried per stage; every configuration counted in SEARCH_RESULTS.json)

### Track A: BOTH. Order: C0 -> S1..S9 -> M1..M10 -> C1

| Stage | Dimension | Values (raw in **bold**) |
|---|---|---|
| C0 | Position rule | **one position at a time**; independent (one swing + one momentum position may be open together, 1% each) |
| S1 | Swing candle | 4 h, **6 h**, 8 h (from 17:00 CT) |
| S2 | Swing width | 2, **3**, 4 candles each side |
| S3 | Swing initial stop | **opposite swing**; ATR15 x 1 / 1.5 / 2 / 3 / 4 / 6; % of price 0.25 / 0.5 / 0.75 / 1.0; points 50 / 100 / 150 / 250 |
| S4 | Swing target | **2 x ATR15**; ATR15 x 1 / 3 / 4 / 6; 0.5 / 0.75 / 1 / 1.5 / 2 / 3 / 4 / 6 R; none |
| S5 | Swing management | **none**; breakeven at 0.5 / 1 R; ATR15 trail 1 / 2 / 3 ATR from +0.5 / +1 R |
| S6 | Swing hours | orders live **17:00 -> 15:30 CT**; 08:30 -> 15:30 CT only; 17:00 -> 08:30 CT only; last fill 12:00 / 14:00 CT; exit **15:45** / 14:50 / 12:00 CT |
| S7 | Range filter | off; 1.5x; **2x**; 3x the 50-session average |
| S8 | Swing direction | **both**; long only; short only |
| S9 | Swing filters | **none**; session trend (prior session close vs SMA20 of session closes, trade only with it); volatility regime (prior session range above / below its 100-session median); skip Monday; skip Friday |
| M1 | Momentum timeframe | M5, **M10**, M15 |
| M2 | Threshold | 60 / 80 / **100** / 120 / 150 |
| M3 | Signal window (bar end, CT) | **08:40-09:30**; 08:40-10:00; 08:40-11:00; 08:30-09:00; 09:00-10:00 |
| M4 | Momentum initial stop | **75 points**; points 50 / 100 / 150; % of price 0.2 / 0.3 / 0.4 / 0.5 / 0.75; ATR(timeframe) x 1 / 1.5 / 2 / 3; prior session range x 0.1 / 0.2 / 0.3 |
| M5 | Momentum target | **none**; 1 / 1.5 / 2 / 3 / 4 / 6 R |
| M6 | Momentum management | **none**; breakeven at 0.5 / 1 R; ATR(timeframe) trail 1 / 2 / 3 / 4 ATR from +0.5 / +1 / +2 R |
| M7 | Momentum exit time | 11:00 / 12:00 / 13:00 / **14:50** / 15:45 CT |
| M8 | Momentum direction | **both**; long only; short only |
| M9 | Momentum filters | **none**; session trend; volatility regime; skip Monday; skip Friday |
| M10 | Signals per day | **first cross only**; up to 2 (a second cross after the first trade closed) |
| C1 | Position rule re-check | one at a time / independent, on the final setting |

- **Score (development):** mean of the PF rank and the R / closed-DD rank. Never return alone.
  - Track A requires >= 400 development trades in total (~7.7 / month, raw 573) so the swing half is not optimised away; momentum trades
    >= 120.
- **Plateau:** each finalist's one-step neighbours (every dimension, one value either side). >= 70% must be profitable in development and the
  neighbours' median PF must be >= 1.05.
- **Validation pick:** the best finalist by validation R / closed DD among those with validation total > 0 and PF >= 1.10.
  - If none qualifies: REJECTED_AT_VALIDATION, and the raw version stays.
  - Track A must also beat the raw BOTH on validation (raw -0.2R).
- **OOS (once):** the pick must be positive with PF >= 1.10. It is shown side by side with raw on every window.

### Track B: MOM only
Stages M1..M10 above, starting from raw MOM, with the momentum-only ledger as the score (>= 120 development trades, raw 167). Then plateau,
validation (must beat raw MOM's +3.0R), OOS, walk-forward, all as above.

## Stage 6 on each final (native Model 4 ledgers, 2019-07-16 -> 2026-11-28)
- Three-way MC (1,000 runs, seed 20261104) and cost stress 1x / 2x / 3x.
- Random-entry control (200 copies, p <= 0.10).
- Best-day dependence (without the 5 best days > 0).
- Buy & hold per window (cached runs).
- Deflated Sharpe with the total configuration count.
- FTMO / prop sim only if it passes and the owner asks.

## Risk / sizing
1% of balance per trade (per setup when independent), lots rounded UP, as in the raw study. Every table shows trades, trades / month and
trades / day.

## Addendum 1 (2026-12-04, before any search result; parity already done: PARITY.json, all gates PASS with spread floor 0)
- Engine frozen with SPREAD_FLOOR = 0 (bar spread as exported) and commission 0.63 points per lot round trip.
- Stage S6 is run as two dimensions: S6a order hours (raw 17:00-15:30 / 08:30-15:30 / 17:00-08:30 / last fill 14:00 / last fill 12:00) then
  S6b swing exit (15:45 / 14:50 / 12:00 CT). Stage S5 / M6 trails use the setup's own ATR (ATR15 at the arm / ATR of the momentum timeframe
  at the signal bar), updated on each M1 close.
- Walk-forward config set: the last stage of track A (C1) has only two values, so the walk-forward runs over the finalists AND their one-step
  plateau neighbours (neighbour map = the plateau map), for both tracks.
- Ties in the stage score are broken by development total R.
