# Gold Breakout QL (version A, v1.21)
XAUUSD · M30 · magic 26120301 · long only

## How it works
It buys gold on a breakout to a 6-day high, only in an uptrend, with a wide ATR stop and an ATR trail from the start.

## Rules as coded
1. Long only [InpSide=1].
2. Direction filter: the close must be above the close 288 M30 bars ago (6 days) [InpDirBars=288].
3. Trend filter: yesterday's D1 close must be above the D1 SMA(20) [InpD1Trend=true, InpD1Period=20].
4. Entry level: the 300-bar M30 high [InpChannelBars=300]. The guarded build holds this level virtually and buys at market when the ask reaches it [InpVirtualStop=true].
5. New entries 01:00-19:59 UTC [InpFirstEntryHour=1, InpLastEntryHour=20]; at most 3 a day [InpMaxPerDay=3].
6. Stop 5 × ATR(14) [InpStopATR=5.0, InpAtrPeriod=14]; target 12.5 × ATR = 2.5R [InpTargetATR=12.5].
7. Trailing 2.5 × ATR from the entry [InpTrailMode=1 immediate, InpTrailATR=2.5].
8. Flat at 20:45 UTC [InpDailyFlat=true, InpFlatHour=20, InpFlatMinute=45].
9. Risk [InpRiskPercent=0.5] % of equity.

## In this profile
- 0.5% risk.

## Known weaknesses
- Optimised on 2019-23 (walk-forward check failed, p 0.45); about 7 trades a month. It is far slower than the profile on its own.

