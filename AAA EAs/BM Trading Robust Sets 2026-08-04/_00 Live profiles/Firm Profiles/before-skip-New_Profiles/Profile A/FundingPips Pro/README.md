# Profile A on FundingPips 2-Step Pro

FundingPips Pro: 6% / 6%, 3% daily (higher of balance / equity), 6% static. Master: Swing add-on needed to hold overnight (+10% of the price, $10 / lot FX and metals, leverage 1:5); news +-5 min. VPS NOT permitted (email 2026-12-24): own PC only.

| Phase | Target | Guard rules (simulated pick) | News | Sim (development years 2020-23) |
|---|---|---|---|---|
| phase1 | 6.0% | day latch at -1.2%, close all at -2.1% today, close all at target | OFF | pass_180 98.22, lost 1.1, median_days 78.0 |
| phase2 | 6.0% | day latch at -1.2%, close all at -2.1% today, close all at target | OFF | pass_180 98.22, lost 1.1, median_days 78.0 |
| funded | -% | close all at -2.1% today | 5 | median_3y 131456, lost_36m 23.0 |

Simulation numbers are in-sample (development starts 2020-23); final MC results: `BM Trading Robust Sets 2026-08-04/Three Profiles 2026-12-24/firm_guards/FINAL-PA.json`.
Not installed on any terminal. Guard live paths are not testable in the MT5 tester (the guard refuses it).
