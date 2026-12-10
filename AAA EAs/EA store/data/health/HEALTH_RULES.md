# Strategy Health rules (frozen 2026-12-09, before the first board was built)

Owner request 2026-12-09 (plan C4): a health check for every strategy. The process is modelled on the
"prop desk" health view that Matteo Conti shows in his video _p0sQu9wsnk: compare the last 100 trades with
Monte Carlo simulations of the strategy's own history, run only the strategies in good health, then size them
for the account.

## Ledger
- Closed trades in R, oldest first. R = net result (after commission and swap) / planned risk at entry.
- Website products: the 5-year native MT5 evidence cache of the recommended mode (`estimated_r`).
- New research strategies: the study's own long native MT5 run; R = net / (risk % x balance before the trade).
  Strategies without a protective stop use 1% of the balance as the unit (labelled).
- Newer trades from a fresh native run (`data/health/v1/sync/<slug>.json`) are appended when they close after
  the last cached trade. Nothing is invented: no ledger means "no ledger".

## Simulation
- Baseline = every trade before the last 100. If that leaves fewer than 100 trades, the whole ledger is used
  and the row is flagged "baseline overlaps the recent trades".
- 10,000 bootstrap paths per window N = 10, 20, 30, 50, 100 trades, drawn with replacement from the
  baseline R; seed 20261209.
- Return percentile = share of paths whose N-trade sum is at or below the actual last-N sum.
- Drawdown percentile = share of paths whose maximum drawdown (R, from the window start) is at or below the
  actual one.

## Status (windows N >= 20; the 10-trade window is shown only)
- CRITICAL: drawdown percentile >= 99 or return percentile <= 1 in any window, or the 100-trade return
  percentile <= 2.5.
- WARNING: drawdown percentile >= 90 or return percentile <= 10 in any window.
- GOOD: otherwise.
- NOT ENOUGH DATA: fewer than 60 trades.

## Limits
- Backtest ledgers, not live fills. The last 100 trades of most strategies fall in years that were already
  seen during research, so "good health" is not untouched out-of-sample evidence.
- Bootstrap assumes trades are independent; clustered losses make real drawdowns more likely than shown.
- Status is a monitoring screen, not a forecast or an instruction to trade.
