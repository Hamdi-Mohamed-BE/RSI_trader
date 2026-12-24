# Gold Donchian Scalper
XAUUSD · M1 (H1 channel) · magic 26122001 · AlgoTradingHub "Donchian Channel Scalper" template, clean-room EA · in the profile since 2026-12-21

## How it works
A gold breakout of the long-term hourly channel: when a one-minute candle closes outside the 175-hour high / low, the EA follows the break with a fixed stop and target, then trails once the trade is well in profit.

## Rules as coded
1. Checked on every closed M1 candle. Channel = highest high / lowest low of the last 175 H1 bars, taken two H1 bars back [InpChannelBars=175].
2. Long: the M1 close is above the channel top. Short: the M1 close is below the channel bottom [InpAllowLong=true, InpAllowShort=true]. Market entry on the next tick.
3. One position per side. After a long, the long side re-arms only after an M1 close below the channel middle (shorts mirror). A long and a short can be open together.
4. Stop 0.5% of the signal price, target 1.0% of the signal price [InpStopPct=0.5, InpTargetPct=1.0], set as fixed prices.
5. Trailing stop: once the trade is 0.5% of price in profit, the stop trails 0.1% of price behind it and only tightens [InpTrail=true, InpTrailStartPct=0.5, InpTrailDistPct=0.1].
6. The stop is moved only when it improves by at least 10% of the trail distance (about 0.02R), and waits 5 seconds after a refused change [InpTrailMinStepPct=10.0]. The research EA moved it on every tick (up to 1,374 changes in one day); the result is the same trade for trade in the tester.
7. No session filter and no time exit. Risk [InpRiskPercent=0.5] % per trade.

## Live-only safety (not visible in the tester)
- After an EA or terminal restart the armed state is rebuilt from the price bars, so an old breakout is not entered late.
- A refused entry is retried for 10 minutes, then the side waits for the channel middle again.
- If the volume is below the broker minimum lot, the guard decides with the minimum-lot rule (1.5x the budget).

## In this profile
- 0.5% of the current balance. The weekend / holiday flat closes it before long market breaks.
- Native parity: the profile wrapper = the research EA, 228 / 228 trades; restart test 99.9%.

## Results since 2020 (native, raw test 2026-12-20)
- Alone: about 2.7 trades a month, +43R in the profile stream (weekend flat applied), win 61%. Daily correlation 0.08 with the rest of the profile, 0.27 with Gold Breakout QL.
- Profile with it (guarded FTMO 1-Step $100k, 0.5%, data from 2020): challenge pass <= 180 days 90.1%, accounts lost 7.1%; funded 3-year median $105.4k (rewards every 30 days). It made the profile better than the gold EA it replaced (89.0% pass, 7.5% lost).

## Known weaknesses
- Few trades; a single test of an online template (not optimised, but picked after the raw test).
- 2022 was flat; most of the R came in the gold trend years.
- Its MT5 result was in line with the Dukascopy real-tick replay (+50.7R vs +49.8R).
