# Twin Continuation — raw test (frozen 2026-12-04, owner confirmed before any result)

Source: Matteo Conti (MatFinOg) video "How to scale a $500k Funded with a bulletproof process" (2026-12-04), PDF page shown at 18:42
("Multicharts Strategy Sheets - Set 2", page 04/07), read frame by frame. Verbatim rules marked [PDF]; our fills of gaps marked [OURS].

## System [PDF]
Swing Breakout + Morning Momentum on one NQ 1-minute chart, ONE POSITION AT A TIME. Exchange time (CT), 24h Globex session.
Costs in his research: 5 USD commission + 1 USD slippage per trade.

### A. Swing Breakout [PDF]
- 6 h candles from 17:00 CT (17-23, 23-05, 05-11, 11-17 CT).
- Swing high = a 6 h high with three lower 6 h highs on each side. While it is untouched a BUY STOP rests at it, re-armed at every 15 m close.
  Sell stop at the swing low, mirrored.
- No orders if the prior session's range is above 2 x its 50-session average. Last fill 15:30 CT.
- Stop at the last confirmed swing on the other side. Target 2 x ATR(14) of 15 m bars from the entry, fixed when the order was armed. Out 15:45 CT.

### B. Morning Momentum [PDF]
- 10 m bars. Oscillator = 3-bar EMA of (close - EMA21) / (3 x ATR14) x 100. Cross above +100 buys, cross below -100 sells, on a bar ending
  08:40-09:30 CT; market on the next bar. Stop 75 points, no target, out 14:50 CT.

## Our fills [OURS]
1. Exness USTEC CFD (NQ points = USTEC points), server UTC; CT = UTC-6 (US standard time) / UTC-5 (US DST). History from 2019-07-16 only.
2. 6 h candles built from H1 bars by CT block; a swing is confirmed when its third right-hand candle is complete. Several untouched swings ->
   the most recent one. Untouched = no later price beyond it (6 h candles after it + the current price).
3. Stop for a swing long = the most recent confirmed swing low (touched or not); skipped if it is not below the entry. Mirror for shorts.
4. Swing entries are virtual stop orders (market order when the price trades through the level) so the control can flip sides; the target
   distance is fixed at the last 15 m re-arm before the fill. Swing orders are live from 17:00 CT to 15:30 CT. After a fill the level is touched,
   so it is not re-armed; the other side can still trade later (one position at a time).
5. Range filter applies to the swing setup only. Session = 17:00 -> 16:00 CT, keyed to the CT date it ends on.
6. Morning Momentum: first cross in the window only, one per day; skipped if a position is open.
7. Size MAIN = fixed 1.0 lot USTEC ($1/point; 1 MNQ = $2/point). Variant RISK1 = 1% of balance to the stop, lots rounded UP. $10k, native
   Model 4, 150 ms delay.

## Variants / controls
BOTH (the system), SWING only, MOM only, BOTH_RISK1, RAND1 / RAND2 = BOTH with the side random at each entry (same stop / target distances).

## Windows / gate
All = 2019-07-16 -> 2026-11-28 (data_split dev / val / OOS, years), plus 6m / 1y / 3y / 5y slices of the all run.
Standard raw gate: PF >= 1.15, dev and val > 0, without the 5 best days > 0, >= 1 trade/month, beats random controls, three-way MC
(resample <= 5%, randomize <= 10%), 2x costs > 0. Buy & hold USTEC compared. Reported per setup and combined.
His claims (not verified): 869 IS trades 2017-01-05 -> 2023-12-08 + 363 OOS, Sharpe 1.87, about +$4.0k/year per MNQ net of $1.70/trade.

## Addendum 1 (2026-12-04, owner, before any full result was seen)
No fixed 1-lot version. Every variant (BOTH, SWING, MOM, RAND1, RAND2) sizes 1% of the current balance to the stop, lots rounded UP
(InpSizeMode=1, InpRiskPercent=1.0). RISK1 dropped (it is now BOTH). R in the report = net / 1% of the balance before the trade.
The interrupted fixed-lot BOTH run (unfinished, no result) is kept in native-INVALID-fixedlot/.
