# Best Plus 16 on FTMO 2-Step

FTMO 2-Step: 10% / 5% targets, 4 trading days per phase, 5% daily from the Prague-midnight balance, 10% static max loss. Funded: news +-2 min, no holding through breaks > 2 h.

| Phase | Target | Guard rules (simulated pick) | News | Sim (development years 2020-23) |
|---|---|---|---|---|
| phase1 | 10.0% | risk 0.25%, close all at the target, per symbol 3x the risk (US100 2%), firm limits (Best Plus 16 2-Step search pick) | OFF | pass_180 95.0, lost 0.0, median_days 57, source FTMO2S_25.json IN all 2022-25, $25k |
| phase2 | 5.0% | risk 0.25%, close all at the target, per symbol 3x the risk (US100 2%), firm limits (Best Plus 16 2-Step search pick) | OFF | pass_180 95.0, lost 0.0, median_days 57, source FTMO2S_25.json IN all 2022-25, $25k |
| funded | -% | risk 0.25%, per symbol 3x the risk (US100 2%), firm limits only (Best Plus 16 2-Step search pick) | 2 | paid_12m_median_25k 16971, lost_12m 5.3, source FTMO2S_25.json IN all 2022-25, $25k |

Simulation numbers are in-sample (development starts 2020-23); final MC results: `BM Trading Robust Sets 2026-08-04/Three Profiles 2026-12-24/firm_guards/FINAL-PLS.json`.
Not installed on any terminal. Guard live paths are not testable in the MT5 tester (the guard refuses it).
