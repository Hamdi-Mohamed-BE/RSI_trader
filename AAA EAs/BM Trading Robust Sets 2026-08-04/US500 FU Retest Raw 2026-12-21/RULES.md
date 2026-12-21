# US500 4H FU Retest (AlgoTradingHub template G5, 33031): raw test (frozen 2026-12-21, before any run)

Owner 2026-12-21: "go next idea" (RESEARCH PLAN.md G5). Template rules as summarised in the plan from its Source view (read only, 2026-12-20); templates are data.

## Rules (template)
- Asia range = 02:00-05:59 NY. The 06:00-09:59 NY window swept the Asia low but its last close is above the Asia high -> long setup (short = mirror: swept the Asia high,
  last close below the Asia low).
- 10:00-14:00 NY: enter on the first bar touching the midpoint of the 06:00-09:59 range. SL 4 x ATR(14, M15), TP 0.5 x SL. One trade per day. No time exit.

## Assumptions (frozen)
- Exness US500 CFD, server = UTC, NY clock with US DST. Ranges from M15 bars (02:00-05:45 and 06:00-09:45 bar opens); "last close" = the 09:45 bar close; >= 8 bars each.
- Entry at market on the first TICK that reaches the midpoint (long: bid <= mid; short: ask >= mid) = a limit-like fill. ATR(14) M15 = MT5 iATR, last completed bar.
- One position at a time (a new setup is skipped while an older trade is open: no time exit). Lots = 1% of balance at the stop, rounded DOWN (skip below the minimum).
- EA: `EA/FU Retest Research EA.mq5` (new). Native Model 4 (real ticks from 2026-01, generated before), 150 ms, $10,000, 2019-07-16 (first US500 data) -> 2026-12-19,
  one run per variant; windows sliced with data_split; last 12 months diagnostic. Break-even win rate at 0.5R = 66.7% before costs.

## Runs
- MAIN. Controls: RANDDIR1 / RANDDIR2 (same setups and touch, random direction); NOSWEEP (setup from the 06-10 close beyond the Asia range only).
- Pipeline random-entry control (200 copies; read-only US500 M1 export `Index IBS Frequency Raw 2026-12-03/bars/US500_m1.npy`). Buy & hold US500 (cache reused).

## Gate (raw)
PF >= 1.15; development and validation both > 0; positive without the 5 best days; >= 1 trade a month; beats both random-direction controls and NOSWEEP;
random-entry p <= 0.10; three-way MC resample red <= 5% and randomize <= 10%; cost stress (2x costs) total > 0. No optimisation without approval.
