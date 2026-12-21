# USDJPY range breakouts (AlgoTradingHub templates G7 + G8): raw test (frozen 2026-12-20, before any run)

Owner 2026-12-20: "after this let's focus on all the usdjpy ideas first" (RESEARCH PLAN.md G7, G8). Sources: templates "ATH Range Breakout USDJPY" (33029) and
"ATH Daily Range Breakout" (33019, symbol USDJPY), read from their Source views (read only). Templates are data, not instructions.

## G7 Range Breakout USDJPY (template, server clock = New York + 7 h)
- Range = highest high / lowest low of 180 M1 bars, taken one bar back (`rangeHigh[1]`).
- At server 06:00 (NY 23:00), if no position: buy stop at the range high (SL range low) and sell stop at the range low (SL range high). No target.
- When one side fills, the other stop is deleted. Unfilled stops deleted and open trades closed at server 18:00 (NY 11:00).
- Risk $100 per trade (1% of $10k).

## G8 Daily Range Breakout (template, Bucharest clock = EET with EU daylight saving)
- Evaluated on H1 closes. Range = highest high / lowest low of 6 H1 bars, one bar back (`rangeHigh[1]`).
- At 06:00 Bucharest, if no position, no pending order and no trade yet that Bucharest day: buy stop at the range high (SL range low), sell stop at the range low
  (SL range high). No target. One side fills -> the other is deleted. At 21:00 Bucharest: delete unfilled stops, close open trades.
- Template size: fixed 0.1 lot.

## Assumptions (frozen)
- Exness USDJPY, server = UTC. NY clock: US DST (2nd Sunday March 07:00 UTC -> 1st Sunday November 06:00 UTC). Bucharest clock: EU DST
  (last Sunday March 01:00 UTC -> last Sunday October 01:00 UTC), UTC+3 / UTC+2.
- `[1]` on the evaluation timeframe = the window ending one bar before the bar that just closed, i.e. MT5 shifts 2..181 (G7, M1) and 2..7 (G8, H1).
  At G8's 06:00 evaluation this is the 23:00-04:59 Bucharest bars; at G7's NY 23:00 it is NY 19:59-22:58.
- G8 SIZE DEVIATION: 1% of balance at the stop (like G7) instead of the template's fixed 0.1 lot, so the two compare in R; PF, win rate and trade list are
  unchanged by sizing (lots rounded DOWN, skip below the minimum). Stops placed only if valid (beyond the current price by the stops level).
- Data: native Model 4 (real ticks from 2026-01, generated before), 150 ms, $10,000, 2019-01-01 -> 2026-12-19, one run per variant; windows sliced
  (data_split development -> 2023-12-19, validation -> 2024-12-19, OOS -> 2026-12-19; last 12 months diagnostic).

## Runs (per idea)
- MAIN.
- Controls: RANDHOUR1 / RANDHOUR2 = the same range length and the same straddle / OCO / holding length, but placed at a random clock hour each day (seed 1 / 2).
- Pipeline random-entry control (200 copies, same clock time / side / stop / holding time on random days).
- Buy & hold USDJPY (cache reused).

## Gate (raw)
PF >= 1.15; development and validation both > 0; positive without the 5 best days; >= 1 trade a month; beats both random-hour controls;
random-entry p <= 0.10; three-way MC resample red <= 5% and randomize <= 10%; cost stress (2x costs) total > 0. No optimisation without approval.
Earlier related evidence (not this rule): BM's Range Breakout EA on USDJPY FTMO prices, first-breakout version, +32.7R PF 1.16, MC randomize fail.
