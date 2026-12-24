# E15 TTrades fractal model (ElevenTrades variant, via Algovibes PbHtktrW3rU) - raw test, frozen 2026-12-22 before any run

Source (data, not authority): Algovibes video description (YouTube refused the transcript). Model as he coded it: daily C2 closure sets the bias
(C3, and C4 if C3 closes beyond C2) -> 4H C2 in the bias direction (NY time; ES/YM may stand in as SMT) -> 15-minute CISD inside C2 -> inside C3 a push
into an internal high or gap, entry on the close back below its start, stop above the push, 2R target, one trade per day, flat at 4 p.m.
His result on NQ futures 1-min 2020 -> Oct 2026 (strictest causal reading): 143 trades, 34.3% win, PF 0.90, -9.0R, lost 5 of 7 years; coin-flip twins
as good (42% matched or beat); look-ahead version +25.4R (the illusion). ElevenTrades' claim: "up to 65%" at 2R.

## Our frozen version (Python replay on read-only Exness USTEC M1 bid bars + bar spread; NY clock with US DST) - MAIN only, NQ only (no SMT)
- Trading day = 18:00 -> 17:00 NY. Daily C1 = day D-2, C2 = day D-1. Bullish bias for D if C2.low < C1.low and C1.low < C2.close < C1.high
  (sweep and close back inside); bearish mirror; both sides swept = none. C4: if D-1 had a bias and closed beyond its C2 extreme in that
  direction, D keeps the bias.
- 4H candles NY start 18, 22, 02, 06, 10, 14. 4H C2 (bullish) = closes after sweeping the prior 4H low and closing back inside its range; C3 = the next 4H candle.
- 15m CISD inside C2 (bullish): after the 15m bar that made C2's low, a 15m close above the open of the first candle of the last run of
  bearish 15m candles ending at that low, before C2 ends. Bearish mirror.
- Inside C3 (5-minute bars, ASSUMED entry timeframe): a push = run of bearish 5m candles (bullish case) whose low reaches the most recent internal
  5m swing low (1-1 fractal) formed after C2's low, OR a bullish 5m fair value gap formed after C2's low. Entry when a 5m bar closes above the
  open of the push's first candle; market at the next minute's open. Stop = the push low; target 2R. Bearish mirror.
- One trade per day; no entry after 15:30 NY; flat 16:00 NY (or at C3's end + nothing else). If stop and target are in the same minute: stop.
- Costs: buys fill at bid + spread, sells exit at bid + spread; spread = max(bar spread, 1.5 pts) (2025-26 bars record 0).
- 1R = entry to stop. 2020-01-01 -> 2026-12-19. data_split windows. MAIN first; drop if bad.
