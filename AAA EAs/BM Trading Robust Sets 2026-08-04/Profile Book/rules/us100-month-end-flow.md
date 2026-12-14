# US100 Month-End Flow
USTEC · M30 · magic 969060500 · long only

## How it works
Buys the Nasdaq on the first trading days of a new month, when fresh monthly inflows usually arrive, and exits the same day.

## Rules as coded
1. Calendar: the first 3 weekdays of the month, counted in New York time [InpCalendarWindow=5].
2. Entry at the first M30 bar at or after 10:30 New York (within 75 minutes) [InpSignalTimeframe=30, InpEntryTime=2]. No candle confirmation, no trend filter [InpConfirmation=0, InpTrendFilter=0]. Long only [InpDirection=0].
3. Stop 1.5 × ATR(14) of M30 below the entry [InpStopMode=0, InpStopValue=1.5]; refused if wider than 6 ATR or if the spread is more than 20% of the risk [InpMaximumSpreadRiskPercent=20.0].
4. Target 2.5R [InpRewardRisk=2.5]; no break-even or trail [InpManagement=0].
5. Time exit after 6 hours [InpMaximumHoldHours=6].
6. Broker clock offset found automatically live [InpUseAutomaticLiveServerOffset=true]. Risk [InpRiskPercent=0.5] % of equity.

## In this profile
- 0.5% risk. About 3 trades a month.

## Known weaknesses
- A calendar effect: it depends on the general up-drift of the Nasdaq and can lose for months in a falling market.
