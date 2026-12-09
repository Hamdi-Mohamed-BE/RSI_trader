# Overnight Range Breakout (Matteo Conti) - raw test rules (FROZEN 2026-12-09, before any run)

Owner: plan E5, "yes test the overnight range breakout". Raw only, no optimisation.
Source: MatFinOg (Matteo Conti) "This Market Anomaly Pays While You Sleep (The Fed Proved It)", youtube ueVIjmC9glg, transcript ~8:40-10:10 (read 2026-12-09).
Claim (NQ futures, 1 contract, since the beginning of 2021, incl. commission + slippage): 521 trades, 53% winners, PF 1.27, about $57,000.
Algovibes' rebuild (YefV4cNKrrw): 531 trades, 53%, PF 1.29, $61k; lost in 2021 and 2022, all the profit from 2024 on.
Tags: [VIDEO] said in the video, [ASSUME] our choice.

## Rules
- Range = high / low of the hour after the cash close, 16:00-17:00 New York [VIDEO]. M1 bars 16:00-16:59 NY; need >= 30 of them, else no trade [ASSUME].
- Market reopens at 18:00 NY (5 pm Central) [VIDEO]. Signal: a candle CLOSES above the range high -> long, below the range low -> short, within the first
  hour [VIDEO "if a candle closes above this range ... within the first hour"; the short mirror is ASSUMED (an ORB), LONG-only is a declared variant].
- Candle = M5 (closes 18:05 ... 19:00 NY) [ASSUME: the timeframe is not stated; M1 is a declared variant]. First breakout only, one trade a night [ASSUME].
- Entry at market on the first tick after the signal candle closes [ASSUME].
- Stop = the other side of the range ("stop at the low of the range") [VIDEO]. Target = 1:1 (same distance as the stop) [VIDEO].
- Exit everything at 03:00 NY ("close at 3 a.m. when the European market opens") [VIDEO; ET assumed].
- Nights: Monday-Thursday evenings (range and reopen on the same day). Friday has no reopen; Sunday has no range [ASSUME]. Holidays: whatever the feed quotes.
- Size: 1% of balance to the stop, lots rounded UP to the step (house raw standard; the video uses 1 contract) [ASSUME].

## Data / feeds
- MAIN feed: FTMO US100.cash read-only M1 export as custom symbol US100.ftmo in the isolated tester (UTC clock, 24 h sessions), 2021-06-01 -> 2026-11-26.
  Native MODEL 1 (M1 OHLC; FTMO real ticks only from 2026-09-21). FTMO US100 commission $0; spread from the bar spread field.
- CROSS-CHECK: Exness USTEC (native Model 4). It has NO quotes 16:00-17:00 NY in 2021-22 and part of that hour in other years, so many nights are skipped.
- Split: data_split on 2021-06-01 -> 2026-11-26 (dev / validation / OOS). $10k, 150 ms.

## Versions
MAIN (M5, both sides), LONG (long only), M1 (M1 signal candle), RAND1 / RAND2 (same nights and times, random side, same stop distance, 1:1),
EXNESS (MAIN on Exness USTEC). Gates: house raw gate, random-entry control, three-way MC, 2x cost, buy & hold US100 (cached if identical).
