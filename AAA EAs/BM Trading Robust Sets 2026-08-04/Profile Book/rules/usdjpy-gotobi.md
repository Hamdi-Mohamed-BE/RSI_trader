# USDJPY Gotobi
USDJPY · M1 · magic 26120801 · Tokyo fix

## How it works
On Japanese gotobi settlement days, the EA sells USDJPY just before the 09:55 Tokyo fix and closes 35 minutes later.

## Rules as coded (strategy 1 Gotobi [InpStrategy=1, InpAllDays=false])
1. Days: from the built-in date table (to 2027-12-30): the 5th, 10th, 15th, 20th, 25th and 30th, and the last day of February, moved back to the previous Japanese business day.
2. Sell at 00:55 UTC [InpEntryMinuteUTC=55]. The live build uses the broker clock.
3. Stop 12 pips [InpStopPips=12]; no target.
4. Close at 01:30 UTC [InpExitMinuteUTC=90].
5. One Gotobi trade per UTC day, checked against the deal history, so a restart does not double-trade.
6. Risk [InpRiskPercent=0.5] % of balance. The PLB inputs (range, OCO, flat hour) are not used by strategy 1.

## In this profile
- 0.5% risk. The no-guard build trades the broker minimum lot if needed.

## Known weaknesses
- The edge is about +2.6 pips per trade on Dukascopy real ticks, but only about +1.3-1.5 pips on FTMO prices after commission ($2.5/lot/side, measured). The profile sim lane is therefore about 15R over 5 years too optimistic.

