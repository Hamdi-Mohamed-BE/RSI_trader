# US100 Friday Range Monday Short (AlgoTradingHub template G4, 33022): raw test (frozen 2026-12-21, before any run)

Owner 2026-12-21: "try G4 now" (RESEARCH PLAN.md G4). Template rules as summarised in the plan from its Source view (read only, 2026-12-20); templates are data.

## Rules (template)
- Monday 09:30 NY open, after a normal Thursday and Friday. Friday's RTH high <= Thursday's RTH high, and Monday's open is inside Friday's RTH range -> sell at market.
- SL = open + 0.1 x D1 ATR(14), TP = open - 1.0 x ATR (10R). Skip if the stop is > 50 points. Flat at 16:00 NY.

## Assumptions (frozen)
- Exness USTEC (Nasdaq 100 CFD), server = UTC, NY clock with US DST. RTH = M1 bars 09:30-15:59 NY. "Normal" Thursday / Friday = both are the two calendar days right
  before Monday's Friday / Thursday (no holiday) and full sessions (first RTH bar <= 09:35, last >= 15:55; half days excluded).
- Monday open = the bid at the first tick of 09:30-09:34 NY (no trade if Monday has no tick then, e.g. a holiday). D1 ATR(14) = MT5 iATR on broker (UTC) daily bars, last completed.
- Lots = 1% of balance at the stop, rounded DOWN (skip below the minimum). One trade per Monday.
- EA: `EA/Friday Range Monday Short Research EA.mq5` (new). Native Model 4 (real ticks from 2026-01, generated before), 150 ms, $10,000, 2019-07-16 (first USTEC data) -> 2026-12-19,
  one run per variant; windows sliced with data_split (development / validation / OOS = last two calendar years); last 12 months diagnostic.

## Runs
- MAIN. Controls: RANDDIR1 / RANDDIR2 = the same signal days, random direction (stop / target mirrored; seed 1 / 2); NOFILTER = sell every Monday 09:30 with the same stop / target.
- Pipeline random-entry control (200 copies, same clock time / side / stop / target on random days). Buy & hold USTEC (cache reused).

## Gate (raw)
PF >= 1.15; development and validation both > 0; positive without the 5 best days; >= 1 trade a month (expected low: flagged, not waived); beats both random-direction
controls and NOFILTER; random-entry p <= 0.10; three-way MC resample red <= 5% and randomize <= 10%; cost stress (2x costs) total > 0. No optimisation without approval.
