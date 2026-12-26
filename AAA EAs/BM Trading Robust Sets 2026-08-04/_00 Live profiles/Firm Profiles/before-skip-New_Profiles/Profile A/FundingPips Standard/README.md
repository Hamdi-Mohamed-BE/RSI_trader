# Profile A on FundingPips 2-Step Standard

FundingPips Standard: 8% / 5%, 3 trading days, 5% daily from the higher of day-start balance / equity, 10% static. Master: trades are AUTO-CLOSED daily unless the Swing add-on is bought; news +-5 min. VPS NOT permitted (FundingPips email 2026-12-24): run the EAs on your own PC. Swing add-on = +10% of the price, $10 / lot on FX and metals, leverage 1:5 on metals and indices (not in the simulation).

| Phase | Target | Guard rules (simulated pick) | News | Sim (development years 2020-23) |
|---|---|---|---|---|
| phase1 | 8.0% | day latch at -2%, close all at target | OFF | pass_180 98.08, lost 0.0, median_days 84.0 |
| phase2 | 5.0% | day latch at -2%, close all at target | OFF | pass_180 98.08, lost 0.0, median_days 84.0 |
| funded | -% | firm limits only (no extra guard rule) | 5 | median_3y 132913, lost_36m 0.0 |

Simulation numbers are in-sample (development starts 2020-23); final MC results: `BM Trading Robust Sets 2026-08-04/Three Profiles 2026-12-24/firm_guards/FINAL-PA.json`.
Not installed on any terminal. Guard live paths are not testable in the MT5 tester (the guard refuses it).
