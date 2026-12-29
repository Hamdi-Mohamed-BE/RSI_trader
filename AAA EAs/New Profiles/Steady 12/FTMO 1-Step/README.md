# Steady 12 on FTMO 1-Step

FTMO 1-Step: 10% target, 3% daily, 10% max loss trailing the highest end-of-day balance, best day <= 50%. Funded: news +-2 min and no holding through breaks > 2 h (weekend flat ON).

| Phase | Target | Guard rules (simulated pick) | News | Sim (development years 2020-23) |
|---|---|---|---|---|
| phase1 | 10.0% | installed FTMO 1-Step guard (2.5% open risk, 2.5% daily reserve, best-day cap 4.9%, symbol cap 1.5% (USTEC 2%), shrink-to-fit, 7 entries / 3 losses a day) | OFF | installed guard sims |
| funded | 10.0% | installed FTMO 1-Step guard (2.5% open risk, 2.5% daily reserve, best-day cap 4.9%, symbol cap 1.5% (USTEC 2%), shrink-to-fit, 7 entries / 3 losses a day) | 2 | installed guard sims |

Simulation numbers are in-sample (development starts 2020-23); final MC results: `BM Trading Robust Sets 2026-08-04/Three Profiles 2026-12-24/firm_guards/FINAL-STD.json`.
Not installed on any terminal. Guard live paths are not testable in the MT5 tester (the guard refuses it).

## One-click BATs (2026-12-29)
- `Steady 12 - FTMO CHALLENGE (one click).bat` and `Steady 12 - FTMO FUNDED (one click).bat`: the only question is the risk % (Enter = 0.5% of the CURRENT balance).
  Balance, NEW vs CONTINUE (from the deal history) and the risk per EA are read from MT5 and shown before the one typed confirmation (wrong-account check).
- Guard (both phases, as agreed 2026-12-04 / 12-24 and simulated): FTMO 1-Step limits from the account size; total open risk 2.5% if every stop hits; US100 2%, gold / USDJPY / BTC 1.5%;
  shrink-to-fit; new entries stop at a 2.5% loss day and after a +4.9% day; 7 entries / 3 losers a day; floor buffer OFF; minimum lot only up to 1.5x the risk; weekend / holiday flat ON.
- Challenge: news guard OFF (FTMO allows news in the evaluation); stops new entries at +10% once the best-day rule holds.
- Funded: news guard +-2 min (+ calendar download and daily task); no target; reward withdrawals re-base the floor.
- Sim of exactly this (`Profiles Swap NightFollow 2026-12-29/final.py`, FINAL.json / FINAL.png): pass <= 180 d 94.2%, lost 0%, median 50 d, funded lost 12 m 0%, $4,886 / month, 3 y median $175.8k.
