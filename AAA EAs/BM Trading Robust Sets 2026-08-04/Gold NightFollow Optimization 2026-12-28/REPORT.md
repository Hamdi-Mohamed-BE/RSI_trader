# Gold NightFollow - optimisation result (2026-12-28): PICK passes validation, but walk-forward FAIL and Monte Carlo randomize FAIL -> NOT QUALIFIED, keep raw
PLAN.md frozen before the search. Engine parity vs native raw: 1,742 / 1,745 trades, +84.8R vs +80.8R (+4.9%, gate 5%) after adding the native holiday hold-over (no 16:00 bar -> held to the
next day's exit, next entry skipped). 82,944 settings (reference 14:00 / 16:00 / 16:55, entry 02:00 / 05:00 / 08:00 / 09:30, exit 12:00-16:55 NY, follow / fade, both / long / short, minimum move,
stop 0.5 / 1 / 1.5% / 1 ATR, target 1-2R, 1R trailing, break-even, no-Monday). Dev 2020 -> 2023-12-29, validation -> 2024-12-29, OOS -> 2026-12-29 (data end 2026-12-24).

PICK = reference 14:00 NY (previous day), entry 02:00 NY, follow both sides, stop 1.5% of price, 1R trailing stop, exit 14:00 NY (plateau 85%).

| | dev | validation | OOS (after the decision) | all | trades/month |
|---|---|---|---|---|---|
| RAW engine | 994 tr +30.7R PF 1.12 DD 12.7R | 250 tr +8.7R R/DD 1.12 | 498 tr +45.4R PF 1.31 | 1,742 tr +84.8R PF 1.18 DD 12.7R | 20.8 |
| PICK engine | 1,011 tr +40.3R PF 1.22 DD 5.6R | 256 tr +8.8R R/DD 2.65 -> PASS | 509 tr +37.4R PF 1.35 | 1,776 tr +86.5R PF 1.26 DD 6.4R | 21.2 |
| PICK native MT5 (NATIVE_PICK.json) | 1,009 tr +39.0R | 256 tr +8.8R | 511 tr +37.2R | 1,776 tr +84.9R PF 1.26 DD 6.4R, win 51.5% | 21.2 |

PICK years (native): 2020 +14.9, 2021 +11.8, 2022 +10.5, 2023 +2.0, 2024 +8.6, 2025 +14.3, 2026 +22.8R. RAW years: +19.1 / +0.7 / +2.2 / +8.8 / +8.5 / +13.9 / +31.6R.
Walk-forward (3 y / 1 y, pre-OOS): chained +0.3R over 117 trades, p 0.41 -> FAIL (fold 2 plateau choice had no test trades). Monte Carlo (GATES.json): reshuffle fine, resample red 0%,
RANDOMIZE red 64% (raw 56%) -> FAIL: about +0.05R a trade, so +0.05R average extra cost per trade (cost-only red 97%) removes the edge. Not qualified: same return as raw with half the
drawdown and every year positive, but thin per trade and not stable across walk-forward folds.


## Stage C (Addendum 2, full exit + timing grid, pipeline 5.2a) - NO_IMPROVEMENT_AT_VALIDATION

277,830 settings = 21 entry/exit-time structures (raw + 20 best stage-A structures) x stop (0.25-2% of price, 0.5-3 x M15 ATR) x target (none, 0.5-6R) x break-even (off / +0.5R / +1R)
x trail (none; R 0.5-1.5; daily ATR 0.25-1; M15 ATR chandelier 1-3; EMA 20/50/120 on M5, 20/50 on M15 and H1) x trail start (entry / +0.5R / +1R). Dev 2020 -> 2023-12-29, frozen selection (`stageC/select_c.py`, `SELECT.json`).

- All 3 finalists are the same structure (reference 14:00 NY, entry 02:00 NY, exit 12:00 NY, follow only moves >= 0.5%) with a 0.5 x M15 ATR stop, 2-3R target, H1 EMA50 or 1.5R trail from +1R:
  dev 204 trades +37-38R PF 1.54-1.56 R/DD 8.3-8.6, plateau 100% - validation 2024 52 trades -5.2 to -8.0R PF 0.64-0.76 -> all FAIL. No pick.
- Walk-forward (3 y / 1 y folds, plateau t pick, 2,000 blind runs): chained -0.1R on 259 trades, p 0.66 -> FAIL.
- Best dev setting per exit option and its validation (`stageC/BEST_BY_OPTION.json`): only % stops held up in validation (best daily-ATR trail val R/DD 4.30, M15 ATR chandelier 1.91,
  no trail 1.50, EMA-from-+0.5R 1.49); every ATR-stop / fixed-target / R-trail / +1R-BE leader lost in validation.
- Graph `stageC/OPTIMIZATION_C.png` (engine): raw 1,742 trades +84.8R PF 1.18 DD 12.7R; stage A pick +86.5R PF 1.26 DD 6.4R; stage B pick 1,776 trades +90.5R PF 1.27 DD 6.5R
  (OOS +36.3R); stage C best dev 500 trades +66.7R PF 1.42 DD 9.5R.

Decision across stages A-C: no version qualifies (walk-forward fails in every stage, MC randomize failed for stage A). Keep raw. The stage A/B structure (02:00 entry vs 14:00 reference, 1.5% stop,
1R or daily-ATR trail) is the best-validated alternative but is not qualified.
