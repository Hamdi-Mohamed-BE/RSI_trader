# DMC Fresh Reaction US100
USTEC · H1 · magic 1090902 · New York session

## How it works
Trades a reaction at yesterday's daily candle body: when an H1 candle rejects the body edge for the first time today, near a weekly or monthly level, it takes the reaction.

## Rules as coded
1. Levels: the high and low of the previous D1 candle body (open / close).
2. Signal on a closed H1 bar [InpDmCSignalTimeframe=16385]: long if the bar traded down to the body low and closed back above it as a green candle; short = the mirror at the body high (rejection only) [InpDmCSignalMode=0, InpDmCConfirmMode=0].
3. Fresh level: at most one earlier M15 touch today (tolerance 0.05 ATR) [InpDmCFreshMode=2, InpDmCFreshTouchTimeframe=15, InpDmCFreshToleranceATR=0.05].
4. The level must be within 0.25 × daily ATR of a weekly or monthly open / close of the last 9 weeks / 13 months [InpDmCHTFProximityEnabled=true, InpDmCHTFProximityATR=0.25].
5. Entries only in the "New York" window of the shared session filter [InpResearchSession=3] (13:00-21:00 on a clock 3 hours behind the server [InpResearchBrokerUtcOffsetMinutes=180]).
6. Market entry. Stop 1.5 × ATR(14) of H1 [InpDmCStopMode=1, InpDmCStopATR=1.5]; target 2R [InpRewardRisk=2.0].
7. Dynamic stop: after an M15 close halfway to the target the stop locks 20% of the path [InpUseDynamicTrailingSL=true].
8. One trade per day, no other open position of this EA. Risk [InpRiskPercent=0.5] % of equity.

## In this profile
- 0.5% risk. About 1.3 trades a month.

## Known weaknesses
- The session window uses a fixed 3-hour clock shift, as tested on Exness (UTC server): there it means 16:00-24:00 UTC. On a broker whose server runs at UTC+2 / +3 (FTMO) the same setting covers a different part of the day than the backtest.
