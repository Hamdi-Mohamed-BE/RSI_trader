# Aggressive Top EAs on FTMO 1-Step

FTMO 1-Step: 10% target, 3% daily, 10% max loss trailing the highest end-of-day balance, best day <= 50%. Funded: news +-2 min and no holding through breaks > 2 h (weekend flat ON).

| Phase | Target | Guard rules (simulated pick) | News | Sim (development years 2020-23) |
|---|---|---|---|---|
| phase1 | 10.0% | installed FTMO 1-Step guard (2.5% open risk, 2.5% daily reserve, best-day cap 4.9%, symbol cap 1.5% (USTEC 2%), shrink-to-fit, 7 entries / 3 losses a day) | OFF | installed guard sims |
| funded | 10.0% | installed FTMO 1-Step guard (2.5% open risk, 2.5% daily reserve, best-day cap 4.9%, symbol cap 1.5% (USTEC 2%), shrink-to-fit, 7 entries / 3 losses a day) | 2 | installed guard sims |

Simulation numbers are in-sample (development starts 2020-23); final MC results: `BM Trading Robust Sets 2026-08-04/Three Profiles 2026-12-24/firm_guards/FINAL-AGG.json`.
Not installed on any terminal. Guard live paths are not testable in the MT5 tester (the guard refuses it).
