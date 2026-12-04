# Twin Continuation optimisation (2026-12-04) - no improvement, keep the raw versions

Owner: optimise both setups (priority) and Morning Momentum with the full pipeline: best stop (ATR / % / points), trailing, and so on.
Plan frozen first: [PLAN.md](PLAN.md) (+ Addendum 1, written before any search result). USTEC, 1R = 1% risk, 2019-07-16 -> 2026-11-28 (end exclusive).
Split: development 2019-07-16 -> 2023-11-28, validation -> 2024-11-28, OOS -> 2026-11-28. The OOS years were already seen in the raw study.

## Verdict

| Track | Search | Validation | Walk-forward | Result |
|---|---|---|---|---|
| A: BOTH (swing + momentum) | 404 configurations | finalists **lose** (-4.5 to -5.0R, PF 0.90-0.91) | FAIL (p 0.69) | **REJECTED_AT_VALIDATION**, keep raw BOTH |
| B: MOM only | 191 configurations | pick +10.4R PF 2.35 (raw +3.1R) | **FAIL (p 0.53)** | pick not qualified; worse than raw in OOS and overall. **Keep raw MOM** |

Nothing improves the system robustly:
- The swing setup's development gains come from a tight stop (0.25% of price) with a 6R target. They vanish in the validation year (swing -7.4R).
- The momentum pick (M15 bars instead of M10, 100-point stop instead of 75) only shifts the result between years. The walk-forward cannot pick
  it from earlier years better than chance.

## Engine and parity
Numba replay of the Exness USTEC M1 bars (bar spread, commission 0.63 points per lot). Parity vs native Model 4 raw runs (PARITY.json):

| Version | Native trades | Engine trades | Same entry (+-2 min) and side | R native -> engine |
|---|---|---|---|---|
| BOTH | 1,034 | 1,017 | 95.0% | +102.8 -> +108.1 |
| SWING | 861 | 843 | 94.3% | +12.2 -> +10.7 |
| MOM | 277 | 277 | 100% | +114.2 -> +117.3 |

All PLAN gates pass (>= 90% matched, R within 15%). Engine figures below are engine R (not native).

## Track A: BOTH

| Window | Raw: trades (/month, /day) | Raw R / PF | Dev finalist 1: trades (/month, /day) | Finalist R / PF |
|---|---|---|---|---|
| Dev | 550 (10.5, 0.50) | +41.8 / 1.39 | 420 (8.0, 0.38) | +179.5 / 2.07 |
| **Validation** | 144 (12.0, 0.57) | -1.4 / 0.95 | 90 (7.5, 0.36) | **-4.5 / 0.91** |
| OOS (diagnostic, after the decision) | 323 (13.5, 0.64) | +67.6 / 2.42 | 183 (7.6, 0.36) | +68.9 / 1.86 |
| All years | 1,017 (11.5, 0.55) | +108.1 / 1.60, closed DD 8.1R | 693 (7.8, 0.37) | +243.8 / 1.83, closed DD 17.8R |

Finalist 1 = both setups may be open together; 8 h swing candles; swing stop 0.25% of price, 6R target, breakeven at 1R, last fill 12:00 CT,
skip Fridays; momentum stop 100 points, 4R target, 4-ATR trail from +0.5R, exit 15:45 CT. The other two finalists are near-copies of it
(same development ledger or one change). Plateau passed (100% of neighbours profitable). They failed only on the validation year.
Years (R) for finalist 1: 2019 +6.7, 2020 +35.7, 2021 +57.6, 2022 +66.7, 2023 +7.7, 2024 +11.7, 2025 +3.8, 2026 +54.0. The gains sit in
2020-22 (the development years it was fitted on); 2023-25 are close to raw.

## Track B: MOM only

| Window | Raw: trades (/month, /day) | Raw R / PF | Pick (M15, 100 pts): trades (/month, /day) | Pick R / PF |
|---|---|---|---|---|
| Dev | 167 (3.2, 0.15) | +58.2 / 1.86 | 141 (2.7, 0.13) | +44.3 / 2.06 |
| Validation | 34 (2.8, 0.14) | +3.1 / 1.18 | 27 (2.3, 0.11) | +10.4 / 2.35 |
| OOS (once) | 76 (3.2, 0.15) | +56.1 / 2.64 | 62 (2.6, 0.12) | +36.2 / 2.60 |
| All years | 277 (3.1, 0.15) | +117.3 / 1.98, closed DD 7.3R | 230 (2.6, 0.12) | +90.9 / 2.26, closed DD 5.7R |
| Last 1 y | 34 | +39.9 / 3.64 | 27 | +27.4 / 3.72 |
| 5 y | 186 | +108.8 / 2.29 | 156 | +81.0 / 2.53 |

The pick passes OOS on its own terms (+36.2R, PF 2.60), but the walk-forward fails (chained +21.9R, p 0.53 vs 2,000 blind runs). It also earns
less than raw in OOS and over all years, with about the same return / drawdown (15.95 vs 16.15). Not an improvement.

## What did not help (stage notes, development)
- Swing: tight fixed stops with far targets looked best in development every time (0.25% / 50-100 points with 4-6R). Range filter and
  direction changed little. Range 1.5x and skip-Friday were marginal.
- Momentum: the threshold, signal window and filters did not beat raw once the 120-trade floor applied. Targets / trailing did not beat
  "no target, out 14:50" on R / DD. Allowing a second cross per day changes nothing.
- Running both setups side by side (independent positions, nothing else changed; labelled diagnostic, engine): it adds the momentum trades
  that the swing half was blocking. Dev 616 trades (11.8 / month) +62.3R PF 1.51; validation 161 trades +0.5R PF 1.01 (raw -1.4R);
  OOS 343 trades +65.3R PF 2.26; all years 1,120 trades (12.7 / month, 0.60 / day) +128.1R PF 1.63, closed DD 8.4R (raw +108.1R, 8.1R).
  The swing half is still about flat (+10.8R over 7 years). Validation +0.5R is a pass only in name (PF 1.01, below the 1.10 rule).

## Not done (by the frozen rules)
No native confirmation, stage 6 or prop sim: nothing qualified. The raw MOM stays the survivor from the raw study (native stage-6 checks
there: MC 0 / 0%, random-entry p 0.005, 2x cost +111R).

Files: PLAN.md, engine.py, parity.py / PARITY.json, search.py / SEARCH_A.json / SEARCH_B.json / search_*.log, wf_oos.py / FINAL.json.
Nothing installed, deployed or pushed.
