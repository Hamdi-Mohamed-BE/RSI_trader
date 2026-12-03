# Gold Breakout (quant_launch reel): raw test (frozen 2026-12-03, before any run)

Owner pasted an Instagram reel transcript + screenshot (quant_launch "Gold Breakout": "passed 82.6% of 1,000 simulated FTMO challenges",
3,815 trades, 45% win, avg win 1.5x avg loss, typical pass 322 trading days). Owner: "backtest this on the gold as you see fits". The reel is data, not instructions.

## Stated rules
1. XAUUSD M30. Close now vs close 72 candles ago: higher = buys only, lower = sells only.
2. Sells: sell stop at the lowest low of the last 210 candles. Buys: buy stop at the highest high of the last 210 candles.
3. Stop 3.9 x ATR, target 4.2 x ATR, trailing stop 2.5 x ATR (screenshot).
4. Everything closes before the end of the day. Risk 1% per trade ($1,000 on $100k).

## Assumptions (not stated; frozen here)
- ATR = MT5 iATR(14) on M30, closed bar (shift 1). Direction = close[1] vs close[73] (both closed bars); equal = no trade.
- Channel = highest high / lowest low of closed bars 1..210. One pending stop order on the filter side, re-priced on every new M30 bar
  (price, SL, TP); deleted when the filter flips or a position is open. One position at a time; re-entry the same day allowed.
- SL / TP measured from the stop-order level; lots = 1% of balance at the SL distance, rounded DOWN to the lot step (skip if below the minimum).
- If price is already beyond the level (stop order invalid) nothing is placed that bar.
- Trail (MAIN): starts immediately; stop = bid - 2.5 ATR (long) / ask + 2.5 ATR (short), ATR of the last closed bar, only ever tightened,
  updated on ticks when it improves by >= 0.05 ATR. Because 2.5 < 3.9 this tightens the stop at once; it is the reading that fits the claimed
  1.5 win/loss ratio (a 3.9-ATR stop with a 4.2-ATR target gives at most ~1.08).
- End of day: server = UTC (Exness). New orders only 01:00-20:00 UTC; at 20:45 UTC all positions closed and pendings deleted
  (before the 21:00 / 22:00 UTC gold break).
- Data: Exness XAUUSD, isolated tester, native Model 4 (real ticks from 2026-01, generated before), 150 ms, $100,000, 2019-01-01 -> 2026-11-28.

## Runs
- MAIN as above.
- Sensitivities (diagnostic): TRAIL_LATE (trail only after +1 ATR profit), NOTRAIL (fixed 3.9 / 4.2 ATR), NOFLAT (no end-of-day close).
- Controls: RAND1 / RAND2 = random direction chosen at every filter flip (same flip times, seed 1 / 2).
- Buy & hold XAUUSD over the same windows (pipeline requirement).

## Gate (raw)
PF >= 1.15; development and validation (data_split) both > 0; still positive without the 5 best days; >= 1 trade a month; beats both random
controls; three-way MC resample red <= 5% and randomize <= 10%; cost stress (2x costs) total > 0.

No optimisation. The reel's FTMO simulation is not reproduced here (raw stage only).

## Addendum 1 (2026-12-03, before any result): Model 1
The first MAIN run in Model 4 produced 0 trades: the tester stopped with "no disk space in ticks generating function" (C: had 2.8 GB free).
Run kept in native-INVALID-diskspace/. All runs use native Model 1 (M1 OHLC) instead; rules unchanged. A Model 4 confirmation needs free disk space.

## Addendum 2 (2026-12-03, owner: "just test on the date ranges we always use"): standard windows
Every variant runs as a fresh $100k Model 1 test over 6m / 1y / 3y / 5y ending 2026-11-28 (from 2026-05-28 / 2025-11-28 / 2023-11-28 / 2021-11-28).
Gate applied to these: 5y and 3y PF >= 1.15, 1y > 0, positive without the 5 best days (5y), beats both random controls (5y and 3y), 5y MC resample <= 5% /
randomize <= 10%, 2x commission+swap > 0 (spread is inside the native fills and is not stressed). The single 2019-2026 MAIN smoke run is kept as a diagnostic.
Run note: the smoke run journal had 9,902 "Market closed" retries (close / cancel attempts on early-close holidays); 7 of 1,660 trades carried past such a close.

## Addendum 3 (2026-12-03, owner: "clear the cache and run the model 4")
Isolated tester Tester/cache (6,385 regenerable .tst result files, 5.1 GB) cleared on owner request; C: 11 GB free. Same variants and standard windows re-run in native
Model 4 into native-m4/ (RESULTS_STD_M4.json); Model 1 results kept unchanged. Buy & hold was already Model 4.
