# Current 12 on FundingPips 2-Step Standard

FundingPips Standard: 8% / 5%, 3 trading days, 5% daily from the higher of day-start balance / equity, 10% static. Master: trades are AUTO-CLOSED daily unless the Swing add-on is bought; news +-5 min. VPS NOT permitted (FundingPips email 2026-12-24): run the EAs on your own PC. Swing add-on = +10% of the price, $10 / lot on FX and metals, leverage 1:5 on metals and indices (not in the simulation).

| Phase | Target | Guard rules (simulated pick) | News | Sim (development years 2020-23) |
|---|---|---|---|---|
| phase1 | 8.0% | open risk <= 2.5%, close all at target | OFF | pass_180 78.8, lost 12.2, median_days 68.0 |
| phase2 | 5.0% | open risk <= 2.5%, close all at target | OFF | pass_180 78.8, lost 12.2, median_days 68.0 |
| funded | -% | open risk <= 2.5% | 5 | median_3y 109724, lost_36m 64.5 |

Simulation numbers are in-sample (development starts 2020-23); final MC results: `BM Trading Robust Sets 2026-08-04/Three Profiles 2026-12-24/firm_guards/FINAL-CUR.json`.
Not installed on any terminal. Guard live paths are not testable in the MT5 tester (the guard refuses it).
