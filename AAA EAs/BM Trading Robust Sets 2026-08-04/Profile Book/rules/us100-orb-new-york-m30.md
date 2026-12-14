# US100 ORB New York M30
USTEC · M30 · magic 961000310 · New York open, 0.5R target

## How it works
A Nasdaq opening-range breakout at the New York open with a small 0.5R target: many small wins, fewer full losses.

## Rules as coded
1. Range: the first 5 minutes from 09:30 New York [InpSessionZone=0, InpSessionHour=9, InpSessionMinute=30, InpOpeningRangeMinutes=5]; weekdays only [InpWeekdaysOnly=true].
2. Range width 0.20-1.80 × ATR(14) on M15 [InpMinRangeATR=0.2, InpMaxRangeATR=1.8].
3. Opening tick volume ≥ 0.60 × the median of the same window over 20 days [InpMinOpeningRelativeVolume=0.6, InpRelativeVolumeDays=20].
4. Entry within 180 minutes [InpTradeWindowMinutes=180]: a closed M30 candle [InpSignalTimeframe=30] with a body ≥ 55% [InpBreakoutBodyMinimum=0.55], relative tick volume ≥ 0.80 [InpMinBreakoutRelativeVolume=0.8], and a close beyond the range by 0.03 ATR [InpBreakoutBufferATR=0.03]. Direct breakout at market [InpEntryMode=0].
5. VWAP, EMA and volume-profile filters OFF [InpRequireVWAP=false, InpUseEMATrend=false].
6. Stop beyond the opposite range edge + 0.10 ATR [InpStopMode=1, InpStopBufferATR=0.1]; refused if wider than 2.0 ATR [InpMaximumStopATR=2.0]. Spread ≤ 12% of the range.
7. Target 0.5R [InpRewardRisk=0.5]; no break-even, no trail [InpBreakEvenAtR=0.0, InpUseDynamicTrailingSL=false].
8. One trade per New York date; flat at 15:55 New York [InpFlatHour=15, InpFlatMinute=55]. Risk [InpRiskPercent=0.5] % of equity.

## In this profile
- 0.5% risk. Under 1 trade a month (49 trades in five years).

## Known weaknesses
- A 0.5R target needs a high win rate to break even (about 67% before costs); a few lost points of win rate turn it negative.
