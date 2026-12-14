# Gold Breakout QL (Together, v1.30)
XAUUSD · M30 · magic 26120301 · both sides (Together)

## How it works
It places a buy stop at the recent M30 high and a sell stop at the recent M30 low at the same time; the first one to fill cancels the other. Wide ATR stop and an ATR trail from the start.

## Rules as coded
1. Both sides [InpSide=0], placed together [InpTogether=true]: buy stop at the channel high AND sell stop at the channel low; a fill cancels the other order. A same-price order is kept as placed [InpSameLevel=2].
2. In Together mode the 288-bar direction filter is not used [InpDirBars=288 has no effect].
3. No D1 trend filter [InpD1Trend=false].
4. Entry level: the 300-bar M30 high [InpChannelBars=300]. Real buy / sell stop orders on both builds [InpVirtualStop=false]; on the guarded build they bypass the guard's entry checks (they are counted as open risk).
5. New entries 01:00-19:59 UTC [InpFirstEntryHour=1, InpLastEntryHour=20]; at most 3 a day [InpMaxPerDay=3].
6. Stop 5 × ATR(14) [InpStopATR=5.0, InpAtrPeriod=14]; target 12.5 × ATR = 2.5R [InpTargetATR=12.5].
7. Trailing 2.5 × ATR from the entry [InpTrailMode=1 immediate, InpTrailATR=2.5].
8. Flat at 20:45 UTC [InpDailyFlat=true, InpFlatHour=20, InpFlatMinute=45].
9. Risk [InpRiskPercent=0.5] % of equity.

## In this profile
- 0.5% risk.

## Known weaknesses
- Optimised long only on 2019-23 (walk-forward check failed, p 0.45). The deployed Together version is an owner choice, not pipeline-qualified: native 2019-26 +201% PF 1.52, about 12.6 trades a month; shorts lost in 2019 and 2023.

