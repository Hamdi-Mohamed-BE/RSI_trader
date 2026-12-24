# DMC level destination (YouTube short Vw04ZoQPjrI "Stop Trading Support And Resistance Like This", Dumb Money Hunter): raw test of OUR version (frozen 2026-12-24, before any run)
The short gives only a level ranking: (1) untested levels first, (2) higher timeframe wins (daily beats 4h), (3) closest level to price, (4) fewest pass-throughs; then
"combine that with the direction price is trending and you have a potential destination". No entry, stop or exit. Owner chose "build my version" (AskUserQuestion 2026-12-24):
the missing parts below are OUR assumptions, frozen before any run. Assets: USTEC and XAUUSD (owner: "do gold and ustec").
## Levels (daily only = the highest timeframe the short names; no 4h levels)
- Body pivots on completed D1 candles of the last 250 days: resistance = a candle's body high (max(open, close)) above the body highs of the 2 candles on each side; support = body low
  below the 2 on each side ("level formed by the body of this candle").
- Tested = any later D1 bar (from the confirming bars to yesterday) or today's bar so far reached the level (high >= resistance / low <= support). Untested = never reached.
- Pass-throughs = D1 candles in the 250 days whose BODY crossed the level (open and close on different sides).
## Trade
- Trend: yesterday's D1 close vs D1 EMA(50) (above = up, below = down).
- At the first tick at/after 09:30 NY (both assets), one decision a day: candidates = UNTESTED daily levels in the trend direction (resistance above the ask for up, support below
  the bid for down). Target = the closest; if the second closest is within 0.25 x D1 ATR(14) of it, the one with fewer pass-throughs (closest on ties).
- Skip if the target distance is < 0.5 x or > 3 x D1 ATR(14) (too small for costs / too far for one session).
- Market entry in the trend direction; TP = the level; SL = the same distance on the other side (1:1); flat at 15:55 NY if neither is hit. Risk 1% of balance, lots rounded down.
## Data
US100 = USTEC.exm1, gold = XAUUSD.exm1 (Exness M1 bars, 24 h sessions; the tester applies the Christmas session table to the real symbols this week). Native MT5 Model 1, 150 ms,
$10,000, 2020-01-01 -> 2026-12-19 (data_split dev / val / OOS). Commission per lot round trip subtracted (custom symbols charge none): USTEC $0.625, XAUUSD $5.50 (measured).
## Order (owner: drop bad ideas early): MAIN on both first. Only if MAIN is not clearly bad: random-direction control, random entry, MC, 2x cost, buy & hold.
Gate: PF >= 1.15, dev and val > 0, positive without the 5 best days, beats the controls, random-entry p <= 0.10, MC resample <= 5% / randomize <= 10%, 2x cost > 0.
