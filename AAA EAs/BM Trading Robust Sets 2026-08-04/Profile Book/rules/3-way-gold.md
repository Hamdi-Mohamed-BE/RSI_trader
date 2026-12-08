# 3 Way Gold: breakout module only
XAUUSD · M15 chart · module magic 930930101

## How it works
Of the three modules in this EA, only the breakout module is ON [InpEnableMomentum=false, InpEnableBreakout=true, InpEnableTurnOfMonth=false]. It trades a 60-bar breakout when price is already at the edge of its 960-bar range and volatility is rising, during the London-New York overlap.

## Rules as coded (the module rules are fixed in the code; the optimised BEST values)
1. Long: an M15 close above the prior 60-bar high, while price is in the top 10% of the prior 960-bar range. Short: the mirror.
2. ATR(14) must be above its 50-bar average.
3. New entries only 12:00-16:00 UTC, and only if the spread is ≤ 0.1 × ATR. The UTC offset is derived from the broker clock [InpAutoServerUtcOffsetLive=true].
4. Entry at market [InpMarketEntries=true]. The tested EA uses a limit 0.5 ATR back, but the guard admits no pending orders.
5. Stop 4 × ATR; target 2.5R; 50% closed at +1R; the rest trails 1.5 × ATR from +1R.
6. Risk [InpRiskPercent=0.5] % of equity per module trade [InpRiskMode=0].

## In this profile
- 0.5% risk per trade.

## Known weaknesses
- The full 3-module version lost on the untouched 2019-21 holdout (watch-only label). The breakout module alone passed the edge scan, but its settings were fitted on 2021-26.

