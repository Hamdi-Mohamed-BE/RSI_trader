# XAU RSI VWAP
XAUUSD · H1 · magic 926400006 · long only

## How it works
It buys gold when an RSI measured on the daily VWAP crosses up out of a deep oversold level, and takes a quick 0.5R target.

## Rules as coded
1. VWAP rebuilt from completed H1 bars, reset at each broker day (tick volume if real volume is missing).
2. RSI(16) of that VWAP series [InpRSILength=16].
3. Buy when the previous RSI value is ≤ 18 and the newest crosses above 18 [InpOversold=18], checked at each new H1 bar. Long only; InpOverbought=80 is not used for entries.
4. Stop below the lowest low of the previous 5 H1 candles minus 0.10 × ATR(14) [InpStopMode=1 SWING, InpSwingLookback=5, InpStopBufferATR=0.10].
5. Target 0.5R [InpExitMode=2, InpRewardRisk=0.5]; 100% closed at the target [InpSignalClosePercent=100].
6. Break-even ON at +0.75R, locking 0.05R [InpUseBreakEven=true, InpBreakEvenAtR=0.75, InpBreakEvenLockR=0.05]. This is beyond the target, so it does not fire in normal fills.
7. ATR trailing OFF [InpUseATRTrailing=false]; no time exit [InpMaximumHoldingBars=0]; all sessions [InpSession=0]; no spread limit.
8. Risk [InpRiskPercent=0.5] % of equity.

## In this profile
- 0.5% risk.

## Known weaknesses
- A 0.5R target needs more than about 67% winners just to break even, and costs eat a large share of each win.
- It failed the 2026-11-05 keep rule on its own (PF 1.06; the development period was negative); it was kept at the owner's request.

