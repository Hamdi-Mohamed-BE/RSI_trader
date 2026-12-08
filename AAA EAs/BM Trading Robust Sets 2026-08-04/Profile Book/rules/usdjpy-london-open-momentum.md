# USDJPY London Open Momentum
USDJPY · M15 chart · magic 980908901 · Wednesday to Friday

## How it works
It measures the first London trading hour and follows that direction until 16:00 London.

## Rules as coded
1. Formation: the 60 minutes from 08:00 London [InpLondonOpenHour=8.0, InpFormationMinutes=60]. London daylight saving and the broker clock are handled [InpUseAutomaticLiveServerOffset=true].
2. Direction: a positive formation move = buy, negative = sell [InpDirection=0 both, InpReverseSignal=false].
3. The move must be at least 0.20 × ATR(14) on M15 [InpMinimumSignalAtr=0.2, InpAtrPeriod=14]; no maximum.
4. Formation tick volume ≥ 25% of the median of the previous 20 same windows [InpMinimumVolumePctMedian=25, InpVolumeLookbackDays=20].
5. ADX(14) on M15 ≥ 20, and DI must agree with the direction [InpUseADXFilter=true, InpADXMinimum=20, InpRequireDIAgreement=true, InpADXTimeframe=M15].
6. Days: Wednesday, Thursday and Friday only [InpTradeMonday=false, InpTradeTuesday=false].
7. Stop: 5 × ATR(14) on M15 [InpStopMode=0 ATR, InpStopAtrMultiple=5.0].
8. No profit target: time exit [InpTargetMode=0 TIME_EXIT]; InpTargetR is not used.
9. Break-even: the stop moves to the entry at +0.75R [InpBreakEvenAtR=0.75]. No trailing stop [InpTrailStartAtR=0].
10. Exit: 30 seconds before 16:00 London [InpExitLondonHour=16.0, InpExitSecondsEarly=30].
11. Risk [InpRiskPercent=0.5] % of equity.

## In this profile
- 0.5% risk per trade.

## Known weaknesses
- Low win rate on stop-outs; on the FTMO-price replay of Sep-Nov 2026 it lost 4.6R (14 trades, 2 wins).
- A 364-run optimisation (2026-11-10) found nothing better in validation.

