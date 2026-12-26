# BTC optimisation of Gold Breakout QL and Noise Band - PLAN (frozen 2026-12-25 before any optimisation run)

Owner 2026-12-25: "1st optimize these EAs for btc maybe they have better settings on it!" (after the raw BTC screen in `Aggressive EAs On BTC 2026-12-25/`).

## Data and engine
- Exness BTCUSD (broker symbol), native MT5 Model 1, $100k, 0.5% of balance, the exact Aggressive package wrapper EX5s (`_00 Live profiles/Packages/Aggressive`),
  only inputs / timeframe change. R per trade = net P&L / initial-stop risk (same as the raw screen).
- Split (pipeline data_split.py, end 2026-12-24 excl.): development 2020-01-01 -> 2023-12-24, validation -> 2024-12-24, OOS 2024-12-24 -> 2026-12-24.
- Search runs cover 2020-01-01 -> 2024-12-24 only (development + validation). OOS runs only for the final pick and the raw version, once, after the decision.
- Disclosure: the raw BTC results (incl. the OOS years) were already viewed in the raw screen, so the OOS is not pristine; settings are still chosen on development only.

## Search (selection on development only)
Stage A - one factor at a time from the raw settings (levels below). Stage B - for the (up to) 5 factors whose best level improves the development objective most:
all combinations of {raw level, best level} (2^k). Stage C - plateau: for the 3 best configs so far, every one-step neighbour on the numeric factors.

Gold Breakout QL (raw: M30, channel 300, stop 5 ATR, target 12.5 ATR, trail 2.5 ATR immediate, flat 20:45 UTC, entries 01-20 UTC, Together, max 3/day):
- timeframe M15 (channel 600) / H1 (channel 150); channel 96 / 192 / 480; stop 3 / 4 / 7 ATR; target none / 7.5 / 20 ATR; trail 1.5 / 4 ATR; trail none; trail after +1 ATR;
  no daily flat; no daily flat + entries 24 h; trend mode (Together off, side both); trend mode + D1 SMA20 filter; max 1 / unlimited per day.
Noise Band (raw: H1, New York clock, reference 09:00, checks 10:00-13:00, flat 15:55, K 1.4, 28 range bars, stop 1.0 x band, target 2R, no trail):
- timeframe M30 (56 bars) / M15 (112 bars); reference 08:00 / 10:00 / 00:00; checks 10-15 / 11-13 / 10-20 (+ flat 23:00); flat 20:00 / 23:00; K 1.0 / 1.2 / 1.7 / 2.0;
  range bars 14 / 56; stop 0.5 / 1.5; target 1R / 3R / none; trail from +1R; trail from +1R with no target.

## Objective, pick and gates (fixed)
- Development objective: R / max closed drawdown (R), only configs with development R > 0, PF >= 1.15 and >= 2 trades a month; tie -> higher R.
- Plateau: a candidate needs >= 70% of its one-step neighbours profitable in development; pick = best objective among plateau-passing configs.
- Validation gate: the pick must have a higher validation R / DD than the raw version (and validation R > 0); else NO_IMPROVEMENT_AT_VALIDATION and the raw version stays.
- Rolling walk-forward (pipeline robustness.walk_forward, 3-year train / 1-year test inside 2020 -> 2024-12-24, plateau pick, 2,000 blind runs): reported; gate p <= 0.10.
- After the decision only: OOS for pick and raw, three-way Monte Carlo, cost stress (2x), random-entry control on the pick.
- Every table shows trades, trades / month and trades / day. Results in R first.
