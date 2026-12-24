# E16 Algovibes "Candle Range Theory, 167k versions" (MZLT8K6FrV4) - gold leads raw test, frozen 2026-12-22 before any run

Source (data, not authority): video MZLT8K6FrV4 + description, read from on-screen slides / burned-in captions (YouTube refused the transcript).
His grid: daily / 4h / 1h candles, every hour; entry candle close or live break on 1/2/3/5/15-min; stops wick / swing / 2 ATR / 2%;
targets range end / middle / 1R / 2R / 3R / none; hold to end of candle 3 or 5; filters none / VWAP / ADX / RSI / MACD / Stoch / Supertrend / FVG /
key levels / bias = 167,362 strategies on NQ + GC futures 1-min 2020 -> Nov 2026, $14 per round trip.
His findings: textbook 4h NQ +$8 / trade (beats 66% of coin flips); best 2020-23 NQ (1h candle at 2 AM, live 2-min entry, stochastic, ATR stop)
+$192 then -$5 / trade from 2024; gold textbook -$40, best 2020-23 gold pick +$197 then -$42. Two gold "suspects" made money in both periods,
long and short, but were FOUND AFTER LOOKING AT ALL YEARS (his words: leads, not results; same rules on Nasdaq: nothing). Their slide only:
- **9 AM sweep:** 1-hour candle, sweep at 9 AM New York; entry 1-min structure break; filter right side of VWAP.
- **6 PM Asia open:** 4-hour candle from 6 PM New York; entry 3-min structure break; filter fair value gap after the sweep.
Stop / target / hold for the two leads are NOT shown -> filled with CRT textbook defaults below (declared assumptions).

## Our frozen version (Exness XAUUSD CFD, server clock UTC, NY clock with US DST)
- C2 = the named candle (09:00-10:00 NY 1h, or 18:00-22:00 NY 4h); C1 = the candle before it (08:00-09:00 / 14:00-18:00, gold pauses 17-18).
- Sweep: during C2, price trades above C1 high (short setup) or below C1 low (long setup). If both sides are swept, no new entry.
- Entry: on the close of an entry-timeframe bar (M1 / M3) during C2, after the sweep, that closes beyond the most recent confirmed 1-1 swing
  low (short) / high (long) formed after the sweep began, while the close is back inside C1's range. Market order at the next tick.
- Filters: 9 AM - short only below / long only above the session VWAP (tick volume, anchored 18:00 NY); Asia - a 3-bar fair value gap in the
  trade direction on M3 between the sweep bar and the signal bar.
- ASSUMED stop = the sweep extreme (the C2 wick so far); target = the other end of C1 (range end); exit at the end of C3 (11:00 / 02:00 NY).
- One trade per setup per day. 1% of balance to the stop, lots rounded down; 1R = initial stop. Native Model 4, 150 ms, $10,000, 2020-01-01 -> 2026-12-19.
- MAIN first per setup (S9, ASIA); drop if bad. Diagnostics only if MAIN is not bad: no-filter versions, random-side controls.
- Comparison: our earlier CRT tests US100 CRT Three Candle (2026-10-29, -63.6R 5y) and CRT Alpha Sweep Renko (2026-11-11, wiped).
