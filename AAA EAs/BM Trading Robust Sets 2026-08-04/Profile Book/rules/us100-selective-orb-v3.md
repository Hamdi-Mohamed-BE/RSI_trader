# US100 Selective ORB V3
USTEC · M5 · magic 86260823 · 10:00-11:30 New York entries

## How it works
A 30-minute New York opening range, a strong volume-backed breakout, then a controlled retest of the broken edge.

## Rules as coded
1. Opening range: 09:30-10:00 New York high/low [InpOpeningRangeMinutes=30]. Broker clock handled automatically.
2. Opening tick activity ≥ 0.60 × its 20-session baseline [InpMinimumOpeningRelativeVolume=0.60, InpBaselineDays=20]; range width 0.05-0.35 × daily ATR [InpMinimumRangeDailyATR=0.05, InpMaximumRangeDailyATR=0.35].
3. Breakout M5 candle: relative tick activity ≥ 0.90 [InpMinimumBreakoutRelativeVolume=0.90], body ≥ 75% of the candle [InpBreakoutBodyMinimum=0.75], close beyond the range by 0.015 × daily ATR [InpBreakoutBufferDailyATR=0.015], on the VWAP side [InpRequireSessionVWAP=true].
4. Retest: within 3 M5 candles [InpMaximumRetestBars=3], tolerance 0.25 range [InpRetestToleranceRange=0.25]; an excursion of more than 0.60 range before the retest cancels the setup [InpMaximumPreRetestExcursionRange=0.60].
5. Time and direction [InpUseTimeDirectionFilter=true]: both directions until 10:29, longs only 10:30-10:59, shorts only from 11:00; no entries after 11:30 [InpEntryCutoffHour=11, InpEntryCutoffMinute=30].
6. Stop beyond the opposite range edge + 0.05 range [InpStopBufferRange=0.05]; rejected if the stop is more than 0.80 × daily ATR [InpMaximumStopDailyATR=0.80].
7. Target 0.5R [InpRewardRisk=0.5]. The original EA uses 2R. Break-even at +1R [InpBreakEvenAtR=1.0], which is beyond the 0.5R target and so never activates.
8. Spread ≤ 10% of the range [InpMaximumSpreadRangePercent=10]. Flat at 15:55 New York [InpFlatHour=15, InpFlatMinute=55].
9. Risk [InpRiskPercent=0.5] % of equity.

## In this profile
- 0.5% risk, 0.5R target.

## Known weaknesses
- Very few trades (a handful per year); its statistics are thin.

