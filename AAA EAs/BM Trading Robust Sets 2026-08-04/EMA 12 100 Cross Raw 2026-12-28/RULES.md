# EMA 12 / 100 cross raw test (frozen 2026-12-28, before the run)
Owner (TradingView screenshot, US100 1h, EMA 12 close + EMA 100 close): buy when EMA12 crosses above EMA100, sell when it crosses below; on each cross close the open trade and open the
opposite one at once (always in the market after the first cross). No stop, no target.
Assets: BTCUSD, XAUUSD, US100 on H1. Data (FTMO prices = source of truth): BTCUSD.ftm2, XAUUSD.ftm2 (2021 FTMO gold has bad spikes -> 2021 also run on XAUUSD.d21 = Dukascopy and
swapped in), US100.h20 (Dukascopy until 2021-09-20 shifted to FTMO level, FTMO after). FTMO swaps on all three (held overnight / weekends as the rule says).
Signal on the close of each H1 bar (EMAs of closes, bars 1 and 2 = the last two closed bars); trade at the next bar's first tick. Start flat until the first cross.
Size: $100,000 notional per trade (lots = 100,000 / (price x contract), rounded down to the lot step); R = net / 1% of the entry notional (1R = a 1% move, no stop).
FTMO commission per lot round trip: XAUUSD $6, US100 $0, BTCUSD $4.375 (ASSUMED as in earlier FTMO studies). Native MT5 Model 1, $100k, 150 ms, ONE run 2020-01-01 -> latest. MAIN only.

## Addendum 1 (2026-12-28, owner "try 5m chart")
Same rules on the M5 chart (EMAs on M5 closes, signal on each closed M5 bar). EA now uses the chart timeframe (_Period); the H1 runs are unchanged by this. Output native-M5/, RESULTS_M5.json, BALANCE_M5.png.
