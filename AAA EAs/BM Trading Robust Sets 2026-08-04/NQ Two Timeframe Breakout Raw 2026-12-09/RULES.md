# NQ two-timeframe breakout (Algovibes E9), RAW rules, frozen 2026-12-09 before any run

Owner: "E9 then C4" (RESEARCH PLAN E9). Source: Algovibes video 0ZM_NRyNvgQ (2026-10-11) "His Strategy Made $32,754. He Refuses to Trade It."
Rules from the video transcript 1:14-2:41 (read in the built-in browser, `source/transcript_rules_excerpt.txt`) and the description (`source/video.description`).
A community member's strategy, built on S&P 500 futures 2021-2025 (his optimisation period). Research only.

## Claim (Algovibes rebuild, CME 1-minute futures, back-adjusted, 1 micro, $1.50 commission, 1 tick slippage each way)
- Nasdaq 2021-2025: +$32,754 with 1 MNQ, ~228 trades a year, in the market about half the time, Sharpe 1.2 (buy & hold 0.5), win 45%.
  S&P +$14,156, Russell +$2,637, Dow +$22. Most Nasdaq profit from shorts ($21.6k of $35.6k before costs). 2023 lost on all four markets (Nasdaq -$2,425).
- Coin-flip entries (200 runs, same exits): none beat the real entries 2021-25 on Nasdaq / S&P, but Nasdaq coin flips still made money (median Sharpe 0.37).
- Unseen 2020: S&P +$5,564 Sharpe 1.8; Nasdaq +$2,241 (below buy & hold). Unseen 2026 to October: all four lost (Nasdaq -$2,260, DD $9,351); 49% of coin flips as good.
- His settings rank 10th of 240 on Nasdaq 2021-25; the top-10 settings had median Sharpe -0.36 in 2026.

## Rules (signals on 5-minute checks, indicators on COMPLETED hourly bars only). LONG; SHORT mirrored.
1. Centre = SMA(100) of H1 closes. A = "average size of an hourly candle" = ATR(14) on H1 (MT5 iATR, simple average of true range).   (ASSUMED: ATR period 14)
2. Band: upper = centre + 1.5 x A, lower = centre - 1.5 x A.
3. Signal price = 0.5 x the just-closed M5 close + 0.5 x EMA(3) of H1 closes.
4. Entry (flat only), at each M5 close: signal crosses ABOVE the upper band (previous check <= its band, now >) -> buy at market; crosses below the lower band -> sell.   (ASSUMED: fresh cross)
5. Stop-and-reverse: stop loss at 1.5 x A (A at entry) against the entry. When it is hit, open the opposite side at market at once (same sizing, new stop
   1.5 x A from the new entry). A flipped trade has the same exits (it can flip again).                                                    (ASSUMED: repeated flips allowed)
6. Trailing exit: once an M5 close is at least 1 x A (at entry) in profit, exit at market on the first M5 close back below (long) / above (short)
   SMA(14) of H1 closes. Then flat; the next entry needs a new cross.
7. No time exit: positions are held overnight and over weekends (as on futures). One position at a time.
8. Risk 1% of balance to the stop (= the flip distance), lots rounded UP (our standard), $10k.

## Runs (native MT5, isolated tester only)
- Exness USTEC (main), US500 (his build market), US30 (Dow). Russell not available. Server clock = UTC.
- 2019-07-16 -> 2026-11-28; data_split windows (OOS = last 2 years, validation = prior 12 months, development before) and his windows
  (in-sample 2021-2025, unseen 2020 and 2026).
- MODEL 1 (1-minute OHLC), 150 ms: only 4.2 GB disk free (Model 4 failed at 2.8 GB on 2026-12-03). Stops are 1.5 x H1 ATR (~50-150 USTEC points), so
  the bar-path error is small; any survivor gets a Model 4 confirmation when disk allows.
- Cases: MAIN; RAND1 / RAND2 (random side on every signal, same exits = his coin flip); STATE (no fresh cross); A100 (A = ATR(100)); NOFLIP (stop = plain exit).
- Futures-style ledger as well: each trade's points x $2 (1 MNQ) - $1.50 commission - 1 tick each way, no CFD swap, to compare with his $32,754.
- Gates (PIPELINE.md raw gate): PF >= 1.15, dev / val / OOS positive, random-entry control p <= 0.10, MC resample / randomize, cost stress 2x,
  best-5-days, buy & hold comparison (cache). Reported with trades, /month, /day. No optimisation without owner approval.
