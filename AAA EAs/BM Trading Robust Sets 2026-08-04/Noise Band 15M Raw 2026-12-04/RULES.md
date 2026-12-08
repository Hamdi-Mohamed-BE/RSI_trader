# Noise Band 15M - raw test rules (FROZEN 2026-12-04, before any run)

Source: Matteo Conti video "How to scale a $500k Funded with a bulletproof process" (youtube _p0sQu9wsnk), 19:21-19:26:
his PDF "Multicharts Strategy Sheets - Set 2", page 07/07 "NOISE BAND 15M. Momentum once price leaves the normal move for the
time of day." (file without a name, orders NoiseLong / NoiseShort, working title). Prop Desk card (19:45): NQ, 15 min, 1 MNQ,
net of $1.70 a trade, 2,872 backtest trades 2020-10-09 -> 2025-01-06, 1,287 out-of-sample trades. Owner approved the listed
rules 2026-12-04 ("let's run the tests raw for now"). Raw only: no optimisation.

Tags: [SHEET] written on his page, [ASSUME] our choice where the sheet is cut off / says "not stated".

## Instrument and clock
- USTEC (Exness CFD) as the NQ proxy; M15 bars; Chicago time (CT, US DST); server = UTC. [SHEET: NQ 15 min, exchange CT] [ASSUME: CFD]
- Weekdays (CT) only. 20 trading days of history before trading. [SHEET]

## Noise band
- Anchors MAIN (cash session): day open = open of the 08:30 CT M15 bar; prior close = close of the prior trading day's last
  bar starting before 15:00 CT (normally the 14:45 bar). [SHEET: "today's open and yesterday's close" for the cash chart]
- Variant H24: open = first M15 bar of the CT date (00:00 CT), prior close = last bar before it. [SHEET: 24h chart, both are midnight]
- Slots = M15 bars CLOSING at 09:00, 09:15 ... 14:15 CT (22 slots). [SHEET "each 15m slot from 09:00 to 14:15"; ASSUME close times]
- sigma(slot) = average over the last 20 complete days of |close of that slot bar - that day's open|, in POINTS. [SHEET text cut off;
  ASSUME points] A day counts only if it has the open bar and all 22 slot bars.
- Upper band = max(open, prior close) + sigma; lower band = min(open, prior close) - sigma. [SHEET: open and prior close as anchors,
  original noise-area model]

## Entry
- Long: a slot bar closes bullish (close > its open) AND close > upper band -> buy at the next bar's open (market, first tick). [SHEET]
- Short: mirror (bearish close below the lower band). [SHEET]
- One position at a time; re-entry on the next qualifying close after an exit; max 10 entries a day (both sides). [SHEET]

## Exit (first of)
- Stop 50 points, target 25 points from the fill (server SL / TP). [SHEET]
- Trail: at a slot bar close, long exits if close < max(upper band, EMA20 M15 close); short if close > min(lower band, EMA20);
  exit at the next bar's open. [SHEET "close back below the band", "trail = higher of band and EMA"]
  Bars closing after 14:15 use the 14:15 band. [ASSUME]
- Flat at 14:30 CT. Nothing held overnight. [SHEET]

## Sizing / test
- 1% of balance risked to the stop, rounded UP to the lot step (house standard). $10k, native MT5 Model 4, 150 ms delay.
- Window 2019-07-16 -> 2026-11-28 (first USTEC data); data_split dev / validation / OOS; standard 6m / 1y / 3y / 5y to 2026-11-28.
  NOTE: his in-sample 2020-10 -> 2025-01 overlaps our whole window; nothing here is untouched by him.

## Versions
- MAIN: the sheet as written (cash anchors).
- H24: midnight anchors.
- NOTRAIL: stop / target / 14:30 only.
- NOREENTRY: max 1 entry a day.
- PCT: stop 0.20% / target 0.10% of the entry price (= 50 / 25 pts at 25,000), because fixed points were 2.3x wider in price terms in 2020.
- RAND1 / RAND2: MAIN with the direction randomised at each signal (control).
- Pipeline: random-entry control (200 copies, p <= 0.10), three-way Monte Carlo, 2x cost stress, best-day dependence, buy & hold (cached).

## Raw gate (house standard)
PF >= 1.15 all; dev and validation both > 0; without best 5 days > 0; >= 1 trade / month; beats random-direction controls;
MC resample red <= 5% and randomize red <= 10%; total > 0 at 2x costs; random-entry p <= 0.10.
