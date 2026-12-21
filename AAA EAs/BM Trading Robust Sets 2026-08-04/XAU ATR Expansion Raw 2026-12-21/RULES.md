# XAU ATR Expansion (AlgoTradingHub template G3, 33018): raw test (frozen 2026-12-21, before any run)

Owner 2026-12-21: "go next idea" (RESEARCH PLAN.md G3). Template rules as summarised in the plan from its Source view (read only, 2026-12-20); templates are data.

## Rules (template)
- XAUUSD H1. Signal bar = the H1 bar that just closed. Its range (high - low) > 2.5 x ATR(120) taken on the prior bar (ATR = simple average of the true range).
- Bullish bar (close > open) with upper wick (high - close) <= 20% of the range -> buy at market at the next bar's open. Bearish bar with lower wick (close - low) <= 20% -> sell.
- Stop loss 1% of price, take profit 2% of price (2R). Template risk $100 per trade (= 1% of $10k).

## Assumptions (frozen)
- Exness XAUUSD, server = UTC (H1 bars on UTC hours). One position at a time (a signal while a trade is open is skipped). No time exit (SL / TP only; trades can be held overnight and
  over weekends - the template has no session rule). Lots = 1% of balance at the stop, rounded DOWN, skip below the minimum.
- EA: `EA/ATR Expansion Research EA.mq5` (new). Native Model 4 (real ticks from 2026-01, generated before), 150 ms, $10,000, 2019-01-01 -> 2026-12-19, one run per variant;
  windows sliced with data_split (development / validation / OOS = last two calendar years); last 12 months diagnostic.

## Runs
- MAIN. Controls: RANDDIR1 / RANDDIR2 = the same signal bars with a random direction (seed 1 / 2). Sensitivity (diagnostic, not a gate): NOWICK = no wick condition.
- Pipeline random-entry control (200 copies, same clock time / side / stop / target on random days). Buy & hold XAUUSD (cache reused).

## Gate (raw)
PF >= 1.15; development and validation both > 0; positive without the 5 best days; >= 1 trade a month; beats both random-direction controls; random-entry p <= 0.10;
three-way MC resample red <= 5% and randomize <= 10%; cost stress (2x costs) total > 0. No optimisation without approval.
Related earlier evidence (not this rule): "ATR Candle Breakout Gold" (BM free EA) failed (`BM Trading Free EAs 2026-12-01/`).
