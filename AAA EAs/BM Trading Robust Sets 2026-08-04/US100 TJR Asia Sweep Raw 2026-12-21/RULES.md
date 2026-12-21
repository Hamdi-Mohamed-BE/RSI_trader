# US100 TJR Asian Session Sweep (AlgoTradingHub template G6, 33021): raw test (frozen 2026-12-21, before any run)

Owner 2026-12-21: "looks bad skip" (G5) -> next idea G6 (RESEARCH PLAN.md). Template rules as summarised in the plan from its Source view (read only, 2026-12-20); templates are data.

## Rules (template)
- Asia range = the 60 M5 bars before 03:00 NY. London 03:00-07:00 NY: entries after a sweep of one side of the Asia range + a structure break (two-candle swings, >= 4 bars).
- SL = London high / low so far, TP = the opposite Asia extreme. One trade per day. Close 08:00 NY.

## Assumptions (frozen)
- Exness USTEC, server = UTC, NY clock with US DST. Decisions on M5 bar closes 03:05-07:00 NY.
- Sweep = a London M5 low below the Asia low (long) / high above the Asia high (short); if both sides were swept, the more recent sweep decides.
- Two-candle swing = M5 bar with a high (low) above (below) the 2 bars before and the 2 bars after (confirmed 2 bars later), the latest one before the current bar.
  Structure break = the current M5 close crosses beyond that swing level (previous close not beyond) and at least 4 bars after the sweep bar.
- Entry at market at the next tick. Long: SL = London low so far, TP = Asia high (short mirror). Skip if the target or stop is already passed. Lots = 1% at the stop, rounded DOWN.
- EA: `EA/TJR Asia Sweep Research EA.mq5` (new). Native Model 4, 150 ms, $10,000, 2019-07-16 -> 2026-12-19, one run per variant; data_split windows; last 12 months diagnostic.

## Runs
- MAIN. Controls: RANDDIR1 / RANDDIR2 (same signal bars, random direction, distances mirrored). Random-entry control (200 copies; read-only USTEC M1 export). Buy & hold USTEC (cache).

## Gate (raw)
PF >= 1.15; development and validation both > 0; positive without the 5 best days; >= 1 trade a month; beats both random-direction controls; random-entry p <= 0.10;
three-way MC resample red <= 5% and randomize <= 10%; cost stress (2x costs) total > 0. No optimisation without approval. Similar CRT / sweep ideas failed before (2026-10-29, 2026-11-11).

## Addendum 1 (2026-12-21, after seeing MAIN lose ~88%; owner: "can you reverse the rules?")
- REV: same signal, opposite side, stop and target distances swapped (stop at the old target level, target at the old stop level) = the true mirror.
- REVD: same signal, opposite side, same stop / target distances. Both chosen after seeing MAIN (post hoc), so a pass needs the full gate and is still hindsight.
