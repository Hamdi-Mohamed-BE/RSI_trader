# Current 12 on The5ers High Stakes

The5ers High Stakes $100k: 10% / 5%, 3 profitable days (>= 0.5%), 4% daily (higher of balance / equity, server time), 8% max loss (static assumed, asked). News +-2 min in every phase. Funded payout cap $4,000 shown on their page (asked).

| Phase | Target | Guard rules (simulated pick) | News | Sim (development years 2020-23) |
|---|---|---|---|---|
| phase1 | 10.0% | open risk <= 2.5%, daily reserve 3.2%, day latch at -1.6%, close all at target | 2 | pass_180 75.65, lost 18.7, median_days 71.0 |
| phase2 | 5.0% | open risk <= 2.5%, daily reserve 3.2%, day latch at -1.6%, close all at target | 2 | pass_180 75.65, lost 18.7, median_days 71.0 |
| funded | -% | open risk <= 2.5%, daily reserve 2.4% | 2 | median_3y 41499, lost_36m 100.0 |

Simulation numbers are in-sample (development starts 2020-23); final MC results: `BM Trading Robust Sets 2026-08-04/Three Profiles 2026-12-24/firm_guards/FINAL-CUR.json`.
Not installed on any terminal. Guard live paths are not testable in the MT5 tester (the guard refuses it).
