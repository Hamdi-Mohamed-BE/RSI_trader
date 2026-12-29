# Nasdaq "Two Down Days" raw test (frozen 2026-12-28, before any run)

Source: Instagram reel by scuta_net (owner link 2026-12-28), Arabic caption: buy QQQ after two down closes in a row, at the second close; sell at the close 3 trading days later.
Claims (QQQ 2015-2026, with costs): +322%, 365 trades, win 59%, max DD 20%; -59% in the 2000 crash. Claims are not evidence.

## Rules (MAIN)
- Instrument: FTMO US100 (Nasdaq 100 CFD), custom symbol US100.ftm2 = read-only FTMO-Server2 M1 export, UTC clock, FTMO swaps (long -710.21 / short +26.36 points), commission 0
  (measured). Owner rule: FTMO prices are the source of truth, tests from 2022.
- "Close" of a day = bid at the decision, 15:55 New York (DST aware); the cash market closes 16:00 NY.
- Down day = today's 15:55 bid < the previous trading day's 15:55 bid (close-to-close, not a red candle).
- Signal: two down days in a row (today down AND the previous trading day down). Flat + signal -> buy at market at 15:55 NY.
- Exit: at the 15:55 NY decision of the 3rd trading day after entry (trading day = a weekday with a 15:55 decision; early-close days 13:00 NY have none and do not count).
- One position, long only, no stop, no target. A signal while in a position is ignored. On an exit day the signal is checked after the exit (exit and new entry on the same close allowed).
- Size: fixed $100,000 notional per trade (lots = 100,000 / (ask x contract), rounded down), not compounding. R = net profit / $1,000 (1R = a 1% move on $100k).
- Holds overnight and over weekends (as in the reel). FTMO funded accounts must be flat before weekends: noted, not applied in the raw test.

## Variants (declared now; run only if MAIN is not bad from the start)
- RAND1 / RAND2: random entries on flat decision days with p = MAIN entries / MAIN flat decision days, same 3-day exit, seeds 1 / 2.
- EVERY: buy on every flat decision day, same exit (drift control).
- H1 / H5: hold 1 / 5 trading days. D3: three down days in a row.
- Buy & hold US100 (price only; the benchmark EA refuses custom symbols).

## Windows / evidence
- Native MT5 Model 1 (M1 bars; FTMO real ticks only from 2026-09), $100k, 150 ms, 2022-01-03 -> 2026-12-19. MAIN also last 12 months (2025-12-19 ->) and 6 months.
- Split (data_split.research_split): dev / val (12 m) / OOS (last 2 y). Nothing is fitted.
- Raw gate: PF >= 1.15, dev and val > 0, without the 5 best days > 0, >= 1 trade / month, beats RAND1 / RAND2, MC resample red <= 5% and randomize red <= 10%, total > 0 at 2x costs.

## Addendum 1 (2026-12-28, owner "just run test from 2020 start till today", before any 2020 run)
- Window 2020-01-02 -> 2026-12-24 (latest data), ONE run; no separate 6m / 1y windows (last 12 months and years are read from the same run).
- Symbol US100.h20 (stitch_us100.py, STITCH.json, ImportH20.mq5): Dukascopy US100 M1 bars until 2021-09-20 (FTMO M1 coverage starts mid-Sep 2021), shifted +16.89 points to the
  FTMO level (median close gap of the overlap week, so no jump), FTMO M1 bars after; FTMO swaps; Dukascopy spread ~1.3-1.4 points vs FTMO 0.6-1.45 (2020-21 slightly pessimistic).
- The first MAIN runs (US100.ftm2 2022-01-03 -> 2026-12-19, + 1y / 6m) are kept in native-2022-ftmo-only/ (all: +52.4% on $100k, PF 1.39, 154 trades).
