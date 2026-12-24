# Noise Band QL2 RAW (QuantLab video FAhbMNE5-TQ, 2026-12-12, transcript read 2026-12-24) - frozen before any run
Owner 2026-12-24: "extract the rules ... the band settings per chart assets" + "start the noise band version raw tests too on each symbol".
Earlier test of QuantLab's website version: `Noise Band Raw 2026-11-11/` (09:30 reference, M30 checks, ATR band, ATR stop / trail) - this is the NEW video version.

## Video rules (SOURCE)
- Reference price = 09:00 New York (30 min before the cash open). Band offset = k x sqrt(K) x average size of the last 28 candles; Nasdaq example k = 1.4 (1.4, 2, 2.4, 2.8 = 1.4 x sqrt K),
  K = 1 at the 10:00 close of the first H1 candle. Candle closes above ref + offset -> buy, below ref - offset -> sell. One trade a day. Every trade has a stop; flat by the close, never overnight.
- Nasdaq 100: H1 candles, breakout in the first 4 hours after the NY open, stop = band offset (119 pts in the example), target = 2 x stop.
- S&P 500: M30 candles, same idea, no target, a trailing stop.
- DAX 40: M30 candles, Frankfurt open, waits out the first hour, then the breakout, held until the close (example: 10:00 candle closes below the band, short 10:30, out 17:30).
- Claimed (MT5 Jan 2019 - Nov 2026, 1% compounding per market alone): Nasdaq +259% 894 trades 52% win DD 8.9%; S&P +113% 1,215 trades 51% DD 11.4%; DAX +586% 1,339 trades 44% DD 16.9%.
  "Tuned per market"; band widths for S&P / DAX, trail size and DAX stop are NOT published.

## Our version (ASSUMPTIONS marked A)
- Candle size = mean(high - low) of the 28 closed candles of the chart timeframe before the signal (overnight candles included, as the video's 28 H1 candles).
- K = number of candles since the reference (bar close time - reference) / timeframe. Entry at market on the next candle's first tick.
- NQ  (USTEC.exm1, H1, New York clock): ref 09:00, checks at the 10:00 / 11:00 / 12:00 / 13:00 closes (A: "first 4 hours" = 13:30, last H1 close 13:00), k 1.4, stop = offset, TP 2R, flat 15:55 NY.
- SP  (US500.exm1, M30, NY): ref 09:00 (A), checks 10:00 -> 13:30 closes (A: same 4 hours), k 1.4 (A), stop = offset, no TP, trail at the initial stop distance behind the best price from +1R (A), flat 15:55.
- DAX (DE30.exm1, M30, Frankfurt clock, EU DST): ref 09:00, checks from the 10:30 close (= the 10:00 candle) to 16:30 (A), k 1.4 (A), stop = offset (A), no TP, no trail, flat 17:25 (A: 5 min before 17:30).
- Native MT5 Model 1 on the 24 h .exm1 copies of Exness M1 bars (avoid the Christmas session table), $10k, 1% of balance rounded UP, 150 ms, 2020-01-01 -> 2026-12-19 (house start 2020).
  Commission per lot round trip added in the analysis (Exness: USTEC 0.625, US500 0.250, DE30 0.623). Results in R (1R = initial stop).
- Run MAIN per symbol first; if clearly bad from the start, drop (house rule). Survivors then get controls (random direction), MC, cost stress.

## Addendum 1 (2026-12-24, before any run of these versions) - DAX settings deduced from the video
Owner: "their DAX had 1000+ trades please double check the rules deeply". Transcript re-read (YouTube, Brave): DAX gives no signal on 688 of 2,002 days (signal on 66%), and a worked
example Fri 2026-11-20: the 10:00 candle closes at 25,020 below the band at 25,116, short 10:30, 19 points from the stop at 11:43, out 17:30 at 24,836 = +1.29R.
On Exness DE30 M30 (server = UTC; the example closes 25,029.7 / 24,839.7, feed ~+4 to +10 points vs the video), ref 09:00 Frankfurt open 25,226.7, 28-candle average 62.4:
- band k = 0.95 reproduces the 25,116 band (ours 25,124.1); k 1.1 reproduces the 66% signal-day share (64.9%; k 0.95 gives 75%, k 1.4 gives 48%).
- stop = 184 / 1.29 = 142.6 points = 1.39 x the band offset (102.6) -> InpStopMult 1.4 (A); consistent with the 11:43 "19 points from the stop" (our high 25,151.2 vs stop 25,172.7).
Versions (all other DAX rules unchanged): DAX_K095 (k 0.95, stop 1.4), DAX_K110 (k 1.1, stop 1.4), DAX_K095_S1 (k 0.95, stop 1.0 = separates the stop effect).
These are deduced from the video's published example, not fitted on our results; still in-sample vs QuantLab's own tuning on 2019-26.
