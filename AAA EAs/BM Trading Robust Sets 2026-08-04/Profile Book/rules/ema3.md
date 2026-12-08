# EMA3
XAUUSD · H4 · magic 3082026 · AAA Final engine

## How it works
A trend-following breakout on gold H4: the candle must close beyond the last five bars while three EMAs agree.

## Rules as coded
1. Checked once per new H4 bar [InpEMA3SignalTimeframe=H4], with no position open for this EA.
2. Structure: the highest high and lowest low of the 5 candles before the just-closed candle [InpPivotBars=5].
3. Long: close > that 5-bar high, close > EMA(200), EMA(20) > EMA(50), and EMA(200) higher than 6 bars ago [InpTrendEMA=200, InpTrendSlopeBars=6]. Short: the mirror.
4. Market entry at the first tick of the new bar.
5. Stop at the opposite 5-bar extreme (long: 5-bar low) [InpEMA3StopMode=0 pivot structure]. Target 1.7R [InpRewardRisk=1.7].
6. No R-trailing [InpUseTrailing=false].
7. Dynamic stop: after a completed M15 candle closes 60% of the way to the target, the stop moves to lock 20% of the entry-to-target path [InpUseDynamicTrailingSL=true, InpDynamicTriggerFraction=0.60, InpDynamicLockFraction=0.20].
8. No spread limit [InpMaxSpreadPoints=0]. Risk [InpRiskPercent=0.5] % of equity.

## In this profile
- 0.5% risk. A wide H4 stop can make even the minimum lot too large for a small account: the guard then trades the minimum lot only if it risks at most 1.5 × the budget, else it skips (on FTMO $10k, 5 of 6 signals were skipped in Sep-Nov 2026).

## Known weaknesses
- Few trades (about 1 a week); most of the profit came from the 2024-26 gold trend.

