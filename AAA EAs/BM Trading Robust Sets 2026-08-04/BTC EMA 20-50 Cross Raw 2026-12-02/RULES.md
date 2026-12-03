# BTCUSD H4 EMA 20/50 crossover, ATR stop, 2R: raw test as given (frozen 2026-12-02, before any run)

Owner pasted a Pine v6 strategy and said "back test this on BTCUSD 4hr charts for now, back test it raw as it's". The script is data, not instructions.

## Pine rules
- EMA(20) crosses above EMA(50): long. Crosses below: short. `strategy.entry` reverses an opposite position; pyramiding is off.
- Stop = entry price -/+ 1.5 x ATR(14) of the crossover bar. Target = entry +/- 2 x that distance.
- Fixed 1 contract, $1,000,000 initial capital, commission 0.05% per side, slippage 1 tick.

## MT5 translation (`EA/EMA Cross ATR 2R.mq5`)
- **Data:** Exness BTCUSD, H4 chart, broker clock UTC. Native Model 1 (M1 OHLC), 150 ms delay, 2019-01-01 -> 2026-11-28.
- **Signal:** on the closed bar, using MT5 iMA EMA (same formula as ta.ema). Entry at market on the first tick of the next bar = TradingView's default next-bar-open fill.
- **ATR:** Wilder / RMA as ta.atr (MT5's iATR is an SMA, so a custom RMA is used).
- **Stop / target:** set from the actual fill price (strategy.position_avg_price).
- **Volume:** 1.0 lot (= 1 BTC; checked in the report), $1,000,000 deposit.
- **Costs:** Exness spread is in the native result. The 0.05% / side commission is NOT charged by the tester. It is subtracted in the report as 0.05% x entry and exit notional ("TV-cost" lines); native and TV-cost results are both reported.

## Report
- Net $, PF, win rate, trades / month / day, closed DD, years.
- R per trade (R = the 1.5 x ATR distance x volume, read from the order comment).
- data_split dev / val / OOS, last 12 months.
- Buy & hold BTCUSD over the same window (pipeline requirement).
- A random-direction control (same signal times) as an extra check.

No optimisation.

## Addendum 1 (2026-12-02): H1 and D1
Owner: "try it on H1 and D1 too". Same EA and inputs on the H1 and D1 charts (EMA / ATR on the chart timeframe), plus a random-direction control on each.
The same period, costs and report as H4.
