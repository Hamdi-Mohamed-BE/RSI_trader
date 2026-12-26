# Current 12 on FundedNext Stellar 2-Step 25K

FundedNext Stellar 2-Step $25k: 8% / 5%, 5 trading days, 5% daily, 10% static. EAs only below $50k with the paid EA add-on; one account per strategy (no identical trades across FundedNext accounts).

| Phase | Target | Guard rules (simulated pick) | News | Sim (development years 2020-23) |
|---|---|---|---|---|
| phase1 | 8.0% | open risk <= 2.5%, close all at target | OFF | pass_180 76.2, lost 12.2, median_days 69.0 |
| phase2 | 5.0% | open risk <= 2.5%, close all at target | OFF | pass_180 76.2, lost 12.2, median_days 69.0 |
| funded | -% | open risk <= 2.5% | OFF | median_3y 27427, lost_36m 64.5 |

Simulation numbers are in-sample (development starts 2020-23); final MC results: `BM Trading Robust Sets 2026-08-04/Three Profiles 2026-12-24/firm_guards/FINAL-CUR.json`.
Not installed on any terminal. Guard live paths are not testable in the MT5 tester (the guard refuses it).
