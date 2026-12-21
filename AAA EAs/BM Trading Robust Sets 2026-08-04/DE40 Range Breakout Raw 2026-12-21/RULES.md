# DE40 Range Breakout (AlgoTradingHub template G9, 33030): raw test (frozen 2026-12-21, before any run)

Owner 2026-12-21: "run the next idea" (RESEARCH PLAN.md G9). Template rules as summarised in the plan from its Source view (read only, 2026-12-20); templates are data.

## Rules (template)
- Range = highest high / lowest low of the New York 01:00-04:00 M1 bars (180 bars), one bar back (same `[1]` convention as the G7 USDJPY template of the same family).
- At New York 04:00 (~10:00 Frankfurt), if no position: buy stop at the range high (SL range low) and sell stop at the range low (SL range high). No target.
- One side fills -> the other stop is deleted (OCO). Unfilled stops deleted and open trades closed at New York 11:00 (hold 420 minutes from placement).
- Template risk $100 per trade (= 1% of $10k).

## Assumptions (frozen)
- Symbol: Exness DE30 (DAX 40 CFD; "DE40" = the same index). Server = UTC. NY clock with US DST (2nd Sunday March 07:00 UTC -> 1st Sunday November 06:00 UTC).
- EA: the UNCHANGED research EA of the USDJPY study (`USDJPY Range Breakouts Raw 2026-12-20/EA`, same EX5, sha in this folder's copy) with inputs
  InpClock=0 (NY), InpRangeTF=M1, InpRangeBars=180, InpPlaceMinute=240 (04:00), InpHoldMinutes=420 (11:00), InpOneTradePerDay=false, InpRiskPercent=1.0.
  Window convention: MT5 shifts 2..181 at the 04:00 bar = NY 00:59-03:58.
- Sizing: 1% of balance at the stop, lots rounded DOWN, skip below the broker minimum; stops only if valid (beyond the price by the stops level).
- Data: native Model 4 (real ticks from 2026-01, generated before), 150 ms, $10,000, 2019-07-16 (first DE30 data) -> 2026-12-19, one run per variant; windows sliced
  with data_split (development / validation / OOS = last two calendar years); last 12 months diagnostic.
- Buy & hold: the Calyx benchmark EA refuses EUR-priced symbols (2026-11-16), so price-only buy & hold from the read-only M1 export (no swap), disclosed.

## Runs
- MAIN.
- Controls: RANDHOUR1 / RANDHOUR2 = the same 180-minute range, straddle, OCO and 420-minute holding, placed at a random clock hour each day (seed 1 / 2).
- Pipeline random-entry control (200 copies, same clock time / side / stop / holding time on random days; read-only DE30 M1 export).

## Gate (raw)
PF >= 1.15; development and validation both > 0; positive without the 5 best days; >= 1 trade a month; beats both random-hour controls;
random-entry p <= 0.10; three-way MC resample red <= 5% and randomize <= 10%; cost stress (2x costs) total > 0. No optimisation without approval.
Related earlier evidence (not this rule): Noise Band on DE30 failed (2026-11-24); Nasdaq 5M / ONB on DE30 failed (2026-11-16); Calyx Range Breakout (gold rule) on other markets weak.
