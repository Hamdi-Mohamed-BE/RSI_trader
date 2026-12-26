# USDJPY Bollinger 80 breakout - raw test (frozen 2026-12-25, before any run)

Source: YouTube short mln4IsL_rZU (Alpha Unpacked, "USDJPY Bollinger Breakout: Lose 6 of 10, Still Profitable?"), transcript via saveto.ai.
Band rule credited to Xinyue Liu (2015) "Empirical Study of Quantitative Investing Model" (daily, long only, Chinese stocks); the video moves it to USDJPY M30, both sides.
Video claim (Jan 2015 -> Dec 2026, 1 lot): 2,727 trades, +$56,763 before costs, +$12,601 after spread / swap / 0.5-pip slippage, win 40.2%, avg win $312 / loss $175,
2015/2017/2018 lost, 2019-2026 positive before costs, 2022 +$12,951; worst DD $14,871 after costs; 5 of 12 years positive after costs.

## Rules (as spoken)
1. USDJPY M30. Bollinger Bands length 80 on close, twice: deviation 2 = outer band, deviation 1 = inner band.
2. Wait for a candle to CLOSE above the upper outer band -> buy; close below the lower outer band -> sell. One position at a time.
3. A buy closes when a candle closes back below the upper INNER band; a sell closes when a candle closes back above the lower inner band. No stop, no target.
4. Still open at 16:55 New York -> close (Fridays 16:50). Start looking again at 18:30 New York.

## Our translation (assumptions, frozen)
- Signal = the just-closed M30 candle, acted on at the first tick of the next candle. Entries only when that tick is between 18:30 and 16:55 NY (Friday 16:50); no entries after the Friday close until Sunday 18:30.
- Any closed candle beyond the outer band while flat is a signal (the video does not say "fresh cross"); after the daily close a still-valid band break re-enters at 18:30.
- Exit check before entry on the same candle; an exit and an opposite entry can happen on the same candle.
- Standard MT5 Bollinger (population standard deviation, iBands). New York clock = UTC with US DST (server = UTC on the .exm1 copy).
- 1 lot per trade (as in the video). R = net USD / $1,000 (1 lot USDJPY = $100k, so 1R = a 1% move). Gross R reported too.

## Data / test
USDJPY.exm1 (Exness M1 bars, 24 h custom symbol, spread from the bars, no commission, swap from the spec), native MT5 Model 1, $100k, 150 ms,
2020-01-01 -> 2026-12-19 (owner rule: start 2020). Windows by data_split: dev 2020-01-01 -> 2023-12-19, val -> 2024-12-19, OOS -> 2026-12-19; last 12 months.
MAIN first; controls / Monte Carlo / cost stress only if MAIN looks worth it (owner: drop bad ideas early).
Raw gate (pipeline): PF >= 1.15, dev / val / OOS each > 0, positive without the best 5 days, beats random-entry and random-side controls, MC + 2x cost.
