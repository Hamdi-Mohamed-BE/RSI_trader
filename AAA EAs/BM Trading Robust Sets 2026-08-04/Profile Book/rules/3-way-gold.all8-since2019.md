# 3 Way Gold: breakout and momentum modules
XAUUSD · M15 chart · module magics 930930100 (momentum) and 930930101 (breakout)

## How it works
Two of the three modules in this EA are ON [InpEnableMomentum=true, InpEnableBreakout=true, InpEnableTurnOfMonth=false]. The momentum module (added 2026-12-15) follows 4-hour trends; the breakout module trades a 60-bar breakout at the edge of a 960-bar range when volatility is rising, during the London-New York overlap. Each module keeps its own position and magic.

## Rules as coded (the module rules are fixed in the code; the optimised BEST values)
1. Momentum (H4): long when the 24-bar change is more than 0.5 × ATR(14), the EMA(50) is rising and the close is above the prior 24-bar high; short = the mirror. Only in the direction of the H4 EMA(200); no new entries on Mondays.
2. Momentum exits: stop 3 × ATR, no fixed target, 50% closed at +1R, the rest trails 1 × ATR from +0.5R.
3. Breakout (M15): long on a close above the prior 60-bar high while price is in the top 10% of the prior 960-bar range; short = the mirror. ATR(14) must be above its 50-bar average.
4. Breakout entries only 12:00-16:00 UTC, and only if the spread is ≤ 0.1 × ATR. The UTC offset is derived from the broker clock [InpAutoServerUtcOffsetLive=true].
5. Breakout exits: stop 4 × ATR; target 2.5R; 50% closed at +1R; the rest trails 1.5 × ATR from +1R.
6. Entry at market for both modules [InpMarketEntries=true]. The tested Full EA version enters with a limit order 0.5 ATR back; the guard admits no strategy pending orders.
7. Risk [InpRiskPercent=0.5] % per module trade [InpRiskMode=0].

## In this profile
- 0.5% risk per module trade. Both modules can be open at the same time (two positions on gold).

## Known weaknesses
- The full 3-module version lost on the untouched 2019-21 holdout (watch-only label); the module settings were fitted on 2021-26.
- The momentum module's tested results use limit entries; market entries fill at a different price (not re-tested natively in this profile).
