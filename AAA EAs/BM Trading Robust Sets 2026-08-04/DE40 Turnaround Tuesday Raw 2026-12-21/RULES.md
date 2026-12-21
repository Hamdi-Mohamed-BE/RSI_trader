# DE40 Turnaround Tuesday (AlgoTradingHub template G10, 33023): raw test (frozen 2026-12-21, before any run)

Owner 2026-12-21: "red go next" (RESEARCH PLAN.md G10). Template rules as summarised in the plan from its Source view (read only, 2026-12-20); templates are data.

## Rules (template)
- Monday (New York date), 02:05-15:55 NY: buy at market the FIRST time the bid is below the daily SMA(40). One trade per Monday.
- Size $10,000 notional. No stop loss, no take profit. Close on Tuesday at 15:55 NY.

## Assumptions (frozen)
- Exness DE30 (DAX 40 CFD), server = UTC, NY clock with US DST. D1 bars = broker (UTC) days; SMA(40) of the last 40 COMPLETED daily closes (no repaint) vs the live bid.
- Notional in account currency (tick value x price / tick size), lots rounded DOWN. If Tuesday has no quotes (holiday), the trade closes at the first tick after Tuesday 15:55 NY.
- EA: `EA/Turnaround Tuesday Research EA.mq5` (new, this study). Data: native Model 4 (real ticks from 2026-01, generated before), 150 ms, $10,000,
  2019-07-16 -> 2026-12-19, one run per variant; windows sliced with data_split (development / validation / OOS = last two calendar years); last 12 months diagnostic.
- R: no stop, so 1R = $100 = 1% of the starting balance (fixed notional, no compounding). Swap and commission are in the native net result.
- Buy & hold price only from the read-only M1 export (the benchmark EA refuses EUR-priced symbols).

## Runs
- MAIN (Monday entry, Tuesday exit).
- Controls: OTHERDAY2 / 3 / 4 = the same rule entering Tuesday / Wednesday / Thursday (exit next day 15:55 NY); NOSMA = Monday entry at 02:05 NY without the SMA condition.
- Random-entry control (robustness.random_entry_control, 200 copies: same NY entry time and holding time on random days; no stop: a never-hit stop scaled so
  the p-value is unchanged).

## Gate (raw)
PF >= 1.15; development and validation both > 0; positive without the 5 best days; >= 1 trade a month; beats the three other-day controls and NOSMA;
random-entry p <= 0.10; three-way MC resample red <= 5% and randomize <= 10%; cost stress (2x costs) total > 0. No optimisation without approval.
Related earlier evidence (not this rule): BM Trading's free Turnaround Tuesday EX5 (defaults) on DE30 2019-26 PF 2.38, 1.6 trades/month (`BM Trading Free EAs 2026-12-01/`).
