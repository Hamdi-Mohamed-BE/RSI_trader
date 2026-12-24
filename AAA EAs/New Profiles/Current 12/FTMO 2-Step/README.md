# Current 12 on FTMO 2-Step

FTMO 2-Step: 10% / 5% targets, 4 trading days per phase, 5% daily from the Prague-midnight balance, 10% static max loss. Funded: news +-2 min, no holding through breaks > 2 h.

| Phase | Target | Guard rules (simulated pick) | News | Sim (development years 2020-23) |
|---|---|---|---|---|
| phase1 | 10.0% | open risk <= 2.5%, close all at target | OFF | pass_180 75.1, lost 12.4, median_days 81.0 |
| phase2 | 5.0% | open risk <= 2.5%, close all at target | OFF | pass_180 75.1, lost 12.4, median_days 81.0 |
| funded | -% | open risk <= 2.5% | 2 | median_3y 110336, lost_36m 64.5 |

Simulation numbers are in-sample (development starts 2020-23); final MC results: `BM Trading Robust Sets 2026-08-04/Three Profiles 2026-12-24/firm_guards/FINAL-CUR.json`.
Not installed on any terminal. Guard live paths are not testable in the MT5 tester (the guard refuses it).
