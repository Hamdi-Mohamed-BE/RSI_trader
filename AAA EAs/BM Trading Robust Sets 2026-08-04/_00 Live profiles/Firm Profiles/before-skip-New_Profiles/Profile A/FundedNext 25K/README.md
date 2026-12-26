# Profile A on FundedNext Stellar 2-Step 25K

FundedNext Stellar 2-Step $25k: 8% / 5%, 5 trading days, 5% daily, 10% static. EAs only below $50k with the paid EA add-on; one account per strategy (no identical trades across FundedNext accounts).

| Phase | Target | Guard rules (simulated pick) | News | Sim (development years 2020-23) |
|---|---|---|---|---|
| phase1 | 8.0% | day latch at -2%, close all at target | OFF | pass_180 96.03, lost 0.0, median_days 84.0 |
| phase2 | 5.0% | day latch at -2%, close all at target | OFF | pass_180 96.03, lost 0.0, median_days 84.0 |
| funded | -% | firm limits only (no extra guard rule) | OFF | median_3y 33214, lost_36m 0.0 |

Simulation numbers are in-sample (development starts 2020-23); final MC results: `BM Trading Robust Sets 2026-08-04/Three Profiles 2026-12-24/firm_guards/FINAL-PA.json`.
Not installed on any terminal. Guard live paths are not testable in the MT5 tester (the guard refuses it).
