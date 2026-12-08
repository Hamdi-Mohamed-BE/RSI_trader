# Asia Breakout
XAUUSD · H1 · magic 290729 · AAA Final engine

## How it works
It trades the break of the Asian range on gold, in the direction allowed by a daily Markov regime filter.

## Rules as coded
1. Asian range: M15 high/low from 00:00 to 07:59 UTC; midpoint = (high + low) / 2.
2. Checked on each new H1 bar from 08:00 to 13:59 UTC. Skipped if this EA already has exposure or has traded that day.
3. Buffer = 3% of the range [InpAsiaBufferPercent=0.03]. Buy: the closed H1 candle closes above high + buffer and its low touched that level. Sell: the mirror.
4. Markov regime [InpUseMarkovRegimeFilter=true]: completed D1 returns over 40 bars [InpMarkovReturnWindow=40] are labelled Bull / Sideways / Bear with a 5% threshold [InpMarkovThreshold=0.05]; transition probabilities need at least 252 labels from up to 2,600 bars. Longs need P(Bull) − P(Bear) > 0.05; shorts need < −0.05 [InpMarkovSignalGate=0.05].
5. Market entry; stop at the range midpoint; target 3R [InpRewardRisk=3].
6. Trailing: after +2R the stop trails 0.5R behind (hard-coded for this strategy; the generic InpTrailStartR / InpTrailDistanceR values are not used) [InpUseTrailing=true].
7. Dynamic stop: after an M15 close halfway to the target, the stop locks 20% of the path [InpUseDynamicTrailingSL=true, trigger 0.50, lock 0.20].
8. No spread limit [InpMaxSpreadPoints=0]. Risk [InpRiskPercent=0.5] % of equity.

## In this profile
- 0.5% risk, market entries only.

## Known weaknesses
- The development years (2021-23) were slightly negative; it was added on 2026-11-18 after a gold drop (hindsight).

