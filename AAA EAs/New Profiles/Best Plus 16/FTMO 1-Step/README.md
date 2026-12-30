# Best Plus 16 on FTMO 1-Step

FTMO 1-Step: 10% target, 3% daily, 10% max loss trailing the highest end-of-day balance, best day <= 50%. Funded: news +-2 min and no holding through breaks > 2 h (weekend flat ON).

| Phase | Target | Guard rules (simulated pick) | News | Sim (development years 2020-23) |
|---|---|---|---|---|
| phase1 | 10.0% | installed FTMO 1-Step guard (2.5% open risk, 2.5% daily reserve, best-day cap 4.9%, symbol cap 1.5% (USTEC 2%), shrink-to-fit, 7 entries / 3 losses a day) | OFF | installed guard sims |
| funded | 10.0% | installed FTMO 1-Step guard (2.5% open risk, 2.5% daily reserve, best-day cap 4.9%, symbol cap 1.5% (USTEC 2%), shrink-to-fit, 7 entries / 3 losses a day) | 2 | installed guard sims |

Simulation numbers are in-sample (development starts 2020-23); final MC results: `BM Trading Robust Sets 2026-08-04/Three Profiles 2026-12-24/firm_guards/FINAL-PLS.json`.
Not installed on any terminal. Guard live paths are not testable in the MT5 tester (the guard refuses it).

## One-click BATs: 0.25% challenge / 0.20% funded (2026-12-30)

- `Best Plus 16 - FTMO CHALLENGE 0.25 (one click).bat` and `Best Plus 16 - FTMO FUNDED 0.20 (one click).bat`
  -> `_00 Live profiles/Firm Best Plus 16/Ready-BestPlus16-FTMO.ps1` (same flow as the Steady 12 one-click BATs; the only question is the risk %, Enter = 0.25 / 0.20).
- Fixed: all 18 charts, open risk 2.5% of the balance, daily reserve 2.5%, NO 7 entries / 3 losers a day limit, shrink-to-fit, per symbol 3x the risk (US100 2%),
  best-day stop 4.9%, minimum lot only if <= 1.5x the risk, floor stop OFF, weekend flat ON, news OFF (challenge) / +-2 min (funded), DI filters ON.
- Evidence `BM Trading Robust Sets 2026-08-04/Best Plus 16 18 FTMO Sim 2026-12-30/` (SCREEN.json, FINAL.json, RUN2026.json, DAYS.json), FTMO prices 2022-2026, IN-SAMPLE
  (the 18 EAs and these risks were picked on the same years). $100k: pass <= 180 d 96.5%, challenges lost 2.0%, funded lost 12 m 0%, 3-year median $163.4k.
  $10k: pass 96.8%, lost 0.7%, but funded lost 12 m 15.2% (0.01-lot minimum = more than 0.20% on many gold trades). Worst fall from a peak 9.05% ($100k) / 9.4% ($10k, account lost 2026-06-05).
  Cost stress +0.04R per trade: pass 82% / 74%, about 1 in 3 funded accounts lost within 12 months.
- Not installed on any terminal; the guard is not testable in the MT5 tester.

## 2026-12-30 out of sample + $25k (Best Plus 16 Out Of Sample 2026-12-30/OOS.json, COMPARE25.json)
All 18 package EAs re-run natively on 2017-2021 data (FTMO gold / USDJPY / BTC, Dukascopy US100). 2020-2021 (never used to pick the EAs or the risk):
4,834 trades (200.6 / month, 9.3 / day) +662R PF 1.39 (2022-26: 28.4R / month, PF 1.39). One-click 0.25 / 0.20 on $25k, 2020-21 starts: pass <= 180 d 100%,
lost 0%, median 48 d, first payout ~day 108 ~$1,900, funded lost 12 m 0%, paid 12 m median $12.6k. 2017-19 starts: pass 64.8%, lost 35% (plan for extra fees).
Without BTC (17) or only EAs >= 40R (15): no better (within noise, slightly less paid). Steady 12 on $25k 2020-21: pass 93.1%, $9.8k.
Exness no guard: same 18 EAs, risk prompt Enter = 0.25% (was 0.5%); no open-risk cap / daily stop on that build.
