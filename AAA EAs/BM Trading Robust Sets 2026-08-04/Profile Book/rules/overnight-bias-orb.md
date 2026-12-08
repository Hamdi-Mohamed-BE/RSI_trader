# Overnight Bias ORB (ONB)
USTEC · M15 · magic 91109001 · New York 09:45-15:30

## How it works
The overnight range sets the day's bias. A 15-minute opening-range breakout is taken only in that direction, and only with ADX trending.

## Rules as coded (strategy 4 [InpStrategy=4]; the rule values are fixed in the code)
1. Overnight range: 00:00-09:30 New York. The live build uses the broker clock.
2. Bias [InpUseBias=true]: if the 09:30 open is in the top third of the range, longs only; bottom third, shorts only; middle third, no trade.
3. Opening range: the 09:30-09:45 M15 bar.
4. Entry: an M15 close beyond the opening range on the bias side with ADX(14) on M15 > 20; market order at the next bar's open. Signal bars must close by 15:15.
5. Stop: 30% of the 15-session ATR (the mean daily true range of the last 15 D1 bars). Target 3 × the stop.
6. One trade a day; flat at 15:30 New York.
7. Risk [InpRiskPercent=0.5] % of equity.

## In this profile
- 0.5% risk.

## Known weaknesses
- From the Matteo Conti interview; its 2026-11-10 optimisation found nothing better in validation. The same rules failed on gold, EURUSD, GBPJPY, UK100 and DE30.

