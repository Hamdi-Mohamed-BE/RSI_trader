# UK100 Monday Dip
UK100 · H1 · magic 2710260 (+2 for this setup) · London Monday

## How it works
On a London Monday it buys the FTSE when it is below its 20-bar average and oversold, and gives it 24 hours to bounce.

## Rules as coded (setup S2 only [InpSetup1=false, InpSetup2=true, InpSetup3=false])
1. Day: Monday on the London clock [InpS2DayMode=0]; at most one S2 entry per Monday.
2. On a closed H1 bar: close < SMA(20) [InpS2MaPeriod=20] and RSI(14) < 40 [InpS2Rsi=40, InpRsiPeriod=14]; no S2 position open.
3. Long only, at market.
4. Stop 2.5 × ATR(14) [InpS2StopAtr=2.5, InpAtrPeriod=14]; target 2R [InpRewardRisk=2.0].
5. Time exit after 24 hours [InpMaxHoldHours=24].
6. Risk [InpRiskPercent=0.5] % of equity. UK100 is priced in GBP.

## In this profile
- 0.5% risk. UK100 is priced in GBP; the sims convert it at an assumed GBPUSD of 1.30.

## Known weaknesses
- About 2 trades a month. Most of the profit came in 2024-26; 2020-23 was flat.

