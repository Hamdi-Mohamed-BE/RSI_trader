# ORB Volume Profile
XAUUSD · M5 · magic 86080707 · New York open

## How it works
The gold opening-range breakout at the New York open, with looser volume checks than the Volume Confirmed version (which is also in this profile).

## Rules as coded
1. Range: 09:30-09:45 New York [InpSessionZone=0, InpSessionHour=9, InpSessionMinute=30, InpOpeningRangeMinutes=15]; weekdays only.
2. Range width 0.20-1.20 × ATR(14) on M15 [InpMinRangeATR=0.2, InpMaxRangeATR=1.2].
3. Opening tick volume ≥ 0.60 × the median of the same window over 20 days [InpMinOpeningRelativeVolume=0.6, InpRelativeVolumeDays=20].
4. Entry within 120 minutes [InpTradeWindowMinutes=120]: a closed M5 candle with a body ≥ 55% [InpBreakoutBodyMinimum=0.55], relative tick volume ≥ 0.80 [InpMinBreakoutRelativeVolume=0.8], and a close beyond the range by 0.03 ATR [InpBreakoutBufferATR=0.03]. Direct breakout at market [InpEntryMode=0].
5. VWAP and EMA filters OFF [InpRequireVWAP=false, InpUseEMATrend=false]. Volume-profile lines are display only.
6. Stop beyond the opposite range edge + 0.10 ATR [InpStopMode=1, InpStopBufferATR=0.1]; refused if wider than 2.0 ATR [InpMaximumStopATR=2.0].
7. Target 2.5R [InpRewardRisk=2.5]. Stop to the entry at +1R [InpBreakEvenAtR=1.0].
8. Dynamic stop: after an M15 close halfway to the target, the stop locks 20% of the path [InpUseDynamicTrailingSL=true].
9. One trade per New York date; flat at 15:55 New York [InpFlatHour=15, InpFlatMinute=55]. Risk [InpRiskPercent=0.5] % of equity.

## In this profile
- 0.5% risk. It often fires on the same days as ORB VP Volume Confirmed (same range and direction), which doubles the gold exposure on those days.

## Known weaknesses
- Tick volume is broker quote activity, not exchange volume.
