# XAU Squeeze Momentum
XAUUSD · H1 · magic 109102301 · long only

## How it works
A volatility-squeeze breakout on gold: when the Bollinger band has been inside the Keltner channel and then releases, it buys if momentum is positive and rising and price is above its long trend.

## Rules as coded
1. Squeeze: Bollinger band (SMA 24, 1.8 standard deviations) inside the Keltner channel (SMA 24 ± 1.3 × mean true range 24) [InpSqueezeLength=24, InpBollingerMultiplier=1.8, InpKeltnerMultiplier=1.3].
2. Signal on a closed H1 bar: the squeeze was ON on the previous bar and is OFF now (release).
3. Momentum = 28-bar linear regression of the close minus the midline of the 24-bar range [InpMomentumLength=28]; it must be above 0 and rising [InpRequireMomentumRising=true].
4. Close above the SMA(200) [InpTrendSMAPeriod=200]. Long only.
5. Daily Markov regime gate ON [InpUseMarkovRegimeFilter=true]: 40-day gold return regimes (up / flat / down at ±5%) [InpMarkovReturnWindow=40, InpMarkovThreshold=0.05]; from the transition counts of past days that were in today's regime, (share that moved up - share that moved down) must be above 0.05, otherwise the long is refused [InpMarkovSignalGate=0.05].
6. Market entry. Stop 3.5 × ATR(14) [InpStopATR=3.5]; target 1.5R [InpTargetR=1.5].
7. ATR ratchet trail 3.5 × ATR on closed H1 bars [InpTrailingMode=1, InpTrailATR=3.5].
8. Momentum exit: close when momentum turns negative or falls by more than half from the prior bar [InpMomentumExitMode=2, InpMomentumFadeFraction=0.5].
9. Monday-Friday, all hours [InpWeekdayMask=62]. Risk [InpRiskPercent=0.5] % of equity.

## In this profile
- 0.5% risk. Uses the Full EA preset ("Safe", Markov gate ON) that the add-one screen tested; the older packages had the gate OFF.

## Known weaknesses
- Few trades: 47 over five years (under 1 a month), so its numbers have wide error bars.
