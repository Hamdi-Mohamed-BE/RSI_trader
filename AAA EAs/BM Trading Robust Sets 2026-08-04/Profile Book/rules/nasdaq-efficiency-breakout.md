# Nasdaq Efficiency Breakout
USTEC · M5 chart · magic 26120811 · New York session, flat by 15:55 NY

## How it works
It buys (or sells) a clean 5-minute breakout in the direction of a rising (falling) short average, but only when price has moved efficiently in a straight line and has already left the day's normal noise range. It then holds with a fixed stop until the end of the session.

## Rules as coded (the tested EXIT version: no trailing stop [InpTrail=false])
1. 5-minute bars, New York time (live: the broker clock is converted to UTC automatically; tester [InpServerUtcOffsetHours=0]).
2. Trend: the closed bar's close is above the 16-bar simple average and the average is rising [InpMaPeriod=16, InpMaMethod=0]. Short: below and falling.
3. Breakout: the close is above the highest high of the previous 8 bars [InpBreakBars=8] (short: below the lowest low).
4. Efficiency: Kaufman efficiency ratio over 20 bars above 0.40 [InpErPeriod=20, InpErMin=0.40] (net move / sum of bar-to-bar moves).
5. Noise band: the close is above max(today's 09:30 open, prior 16:00 close) x (1 + average move from the open at that time of day over the last 14 sessions) [InpUseBand=true, InpBandDays=14]. Short: below the lower band.
6. Signal bar closes between 09:40 and 15:00 NY [InpFirstMin=580, InpLastMin=900]; market order immediately after. Both sides [InpSides=0].
7. Stop 2 x ATR(14) of M5 from the entry [InpStopAtr=2.0, InpAtrPeriod=14]; no target; no trailing (the 3.5 ATR trail input [InpTrailAtr=3.5] is not used).
8. Exit at 15:55 NY [InpFlatMin=955], or at the stop. One position at a time; a new entry is allowed after an exit, no daily limit [InpMaxPerDay=0].
9. Risk to the stop [InpRiskPercent=0.5] % of balance, lots rounded UP to the lot step (the guard then cuts the size to its budget).

## In this profile
- Runs next to Nasdaq 5M (both on USTEC, different magics). Nasdaq 5M enters once at 09:35 NY and holds overnight; this EA trades intraday breakouts and is always flat by 15:55 NY.
- 0.5% risk. No risk factor (the Nasdaq 5M factor does not apply to it).
- Build edits (tester path unchanged): live broker clock; after an EA / terminal restart an open position is no longer closed by mistake (it is closed only if it was opened on an earlier NY day).

## Known weaknesses
- Found from a YouTube rebuild (Algovibes) and tested on the same years it is now used on; not untouched data. The video's futures result (+197R, PF 1.40) was largely reproduced on the Exness CFD (trailing version +163.6R PF 1.28; EXIT version better).
- About 40% winners; most profit comes from a minority of trend days. S&P 500 and Dow versions failed (PF 1.09-1.11).
- Same market as Nasdaq 5M, Overnight Bias ORB, Selective V3 and Morning Momentum, so Nasdaq-heavy days add up. In the guarded FTMO 1-Step sim, adding it raised the pass rate within 60 days but more accounts were lost (6.5% vs 2.6%) and the worst day got deeper.
- US half-days (early close) are not in the rules; the Calyx Weekend Flat helper closes EA trades before such breaks.
