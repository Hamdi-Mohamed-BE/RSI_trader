# Live Profile (Exness, no prop guard) - 2026-12-29

Owner: "build the live profile bat for exness make it ask for risk max and min!" + "these live should not be same as ftmo eas ... should not effect each other".

Launcher: `AAA EAs/New Profiles/Live Profile/Exness (no guard)/Live Profile - Exness - no guard.bat`
Package: `_00 Live profiles/Packages/Live13` (VERSION LIVE13-20261229-NOGUARD), built by `build.py` (`python build.py`; `python build.py installer` = no recompile).
Evidence: `Live Profile 10K 2026-12-29/REPORT.md` (Exness native runs, simulation, in-sample; scheme DDL 1-3%).

## EAs (13 charts)
Nasdaq Efficiency Breakout, USDJPY Breakout NYC, NQ Premarket Box A1, NQ Premarket Box B2, Nasdaq Overnight Bias ORB, USDJPY London, USDJPY Gotobi,
Gold Channel Breakout (Together), Nasdaq Relative Strength, Gold Donchian Scalper, Gold EMA3, DAX 5am Box, Nasdaq 5M (EMA120 trail, skip, DI ON).
Each wrapper is compiled from the SAME source as the natively tested EX5 (hash-checked in build.py). Only two shared includes changed (below).

## Separate from FTMO / other profiles
- own EX5 names `Calyx Live13 - <key>`, own Experts / chart profile folder `Calyx LIVE13 NOGUARD`, own setup folder `CalyxLive13Setup`
- own magic numbers 72913010 ... 72913130 (step 10; USDJPY NYC slot 2 = +1). build.py refuses any magic (or +1) used by any other package SET.
  The start-up heartbeat file in Common\Files is named by magic, the order lock by account login, the high-start file `CalyxLive13-start-<login>.txt`.

## Risk (installer asks Risk MIN % [1] and Risk MAX % [3])
- risk % = MAX at the highest closed balance since install, falling linearly to MIN at 15% below it (MIN below that); back to MAX at a new high
- deposits / withdrawals move the high by the same amount; a re-run keeps the high start (`-ResetPeak` starts again from today)
- max risk per trade 2,500 (account currency; `-MaxRiskMoney`, 0 = off)
- lots rounded DOWN to the risk; broker minimum lot only if it risks <= 1.5x the budget, else skipped
- total open risk of ALL positions on the account (to their current stop; no stop = MAX %) <= 9% of balance (`-OpenRiskCap`); an entry that does not fit is cut to the room left if >= 0.5%, else refused
- no new entries after today's closed loss reaches 6% of the day-start balance (`-DailyStop`; broker server day, Exness = UTC); own pending entries are deleted
- weekend / holiday flat ON, news guard OFF, no-opposite OFF (as simulated)

Code: `mql/RiskSupport.mqh` (InpLiveRisk*, sizing) and `mql/CalyxNoOpposite.mqh` (order gate + LR_Tick); originals kept as `*.orig.mqh`.
InpLiveRisk=false (default) = the old code path.

## Differences from the simulation (disclosed)
- pending stop orders (USDJPY NYC, Gold Channel Breakout, Gotobi pending slot) are checked when PLACED, not again when they fill (the simulation checked at fill)
- the simulation drew the daily stop from UTC days; live uses the broker server day (Exness = UTC)
- live trading costs / slippage beyond the backtest are not modelled

## Checks
- `parity.py run` -> PARITY.json: OLD (tested EX5) vs NEW (Live13, rules off) trade for trade; ON (rules on, $10k, 1-3%)
- `parity.py harness` -> HARNESS.json: tester harness of the account rules (LiveRiskHarness.mq5)
- BAT `-ValidateOnly` PASS
