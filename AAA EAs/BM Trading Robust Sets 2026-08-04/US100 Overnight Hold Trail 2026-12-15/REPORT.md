# US100 overnight / weekend holding + trailing stops: results (2026-12-15)

Rules frozen first: RULES.md. Python replay of the since-2019 native entries of the five intraday US100 EAs in Best 1-Step, exits replayed on
Exness USTEC M1 bars 2019-07-16 -> 2026-12-14 with overnight swap (longs 6.2 pts/night, Friday x3) and weekend gaps. Not native MT5. In-sample.
Files: engine.py, PARITY.json, SCREEN.json (every variant: all / dev / val / OOS).

## Parity (production exits replayed vs native MT5)
| EA | Trades | Within 0.05R | Native R | Replay R |
|---|---|---|---|---|
| Overnight Bias ORB | 791 | 97.7% | +122.0 | +120.9 |
| Morning Momentum | 279 | 92.8% | +108.1 | +111.8 |
| Nasdaq Efficiency Breakout | 1,078 | 95.8% | +231.2 | +236.6 |
| Relative Strength | 996 | 99.1% | +83.2 | +84.1 |
| Selective ORB V3 | 63 | 100% | +10.5 | +10.4 |
PASS (>= 90% within 0.05R, total within 5%).

## Production vs the best overnight and weekend versions (R = initial-stop units; DD = closed-trade max drawdown in R)
| EA | Version | Trades | /month | /day | R | PF | DD R | R/DD | dev / val / OOS R |
|---|---|---|---|---|---|---|---|---|---|
| ONB | production (flat 15:30) | 791 | 9.0 | 0.41 | +120.9 | 1.36 | 9.7 | 12.5 | +50.2 / +31.8 / +38.9 |
| ONB | overnight, trail 1.5R, skip | 764 | 8.7 | 0.40 | +137.5 | 1.38 | 10.6 | 13.0 | +61.5 / +26.1 / +49.8 |
| ONB | overnight, as is, skip | 726 | 8.2 | 0.38 | +166.0 | 1.36 | 21.1 | 7.9 | +73.8 / +49.1 / +43.1 |
| ONB | weekend, trail 2R, replace | 791 | 9.0 | 0.41 | +135.8 | 1.30 | 15.9 | 8.5 | +53.9 / +35.4 / +46.6 |
| MOM | production (flat 15:50 NY) | 279 | 3.1 | 0.14 | +111.8 | 1.93 | 9.0 | 12.4 | +54.1 / +5.9 / +51.8 |
| MOM | overnight, replace | 279 | 3.1 | 0.14 | +155.4 | 1.84 | 13.3 | 11.7 | +55.1 / +20.0 / +80.2 |
| MOM | weekend, replace | 279 | 3.1 | 0.14 | +199.3 | 1.93 | 24.4 | 8.2 | +65.1 / +0.2 / +134.0 |
| NEB | production (flat 15:55) | 1,078 | 12.8 | 0.59 | +236.6 | 1.36 | 22.0 | 10.8 | +134.2 / +35.5 / +66.9 |
| NEB | same day, trail 3R | 1,078 | 12.8 | 0.59 | +243.2 | 1.38 | 22.3 | 10.9 | +125.9 / +45.1 / +72.2 |
| NEB | overnight, skip | 869 | 10.3 | 0.47 | +315.4 | 1.44 | 36.1 | 8.7 | +160.5 / +64.3 / +90.6 |
| NEB | weekend, skip | 658 | 7.8 | 0.36 | +413.7 | 1.65 | 57.7 | 7.2 | +247.2 / +59.0 / +107.5 |
| RS | production (target 1.0x range, flat 15:58) | 996 | 11.8 | 0.55 | +84.1 | 1.26 | 12.9 | 6.5 | +36.9 / +16.2 / +31.0 |
| RS | **same day, no target, trail 1.5R** | 996 | 11.8 | 0.55 | **+97.2** | 1.30 | **11.1** | 8.8 | +38.1 / +19.9 / +39.2 |
| RS | overnight, no target, trail 2R, skip | 691 | 8.2 | 0.38 | +99.8 | 1.28 | 21.9 | 4.6 | +25.3 / +50.1 / +24.3 |
| SEL | production (target 0.5R, flat 15:55) | 63 | 0.7 | 0.03 | +10.4 | 1.87 | 4.0 | 2.6 | +4.7 / +2.1 / +3.6 |
| SEL | **same day, no target, trail 1.5R** | 63 | 0.7 | 0.03 | **+26.9** | 2.54 | 4.0 | 6.7 | +17.4 / +4.0 / +5.6 |
| SEL | overnight, no target, trail 2R, skip | 61 | 0.7 | 0.03 | +35.0 | 2.26 | 7.6 | 4.6 | +16.9 / +8.1 / +9.9 |

## Findings
- Holding overnight or over weekends adds R for ONB, MOM and NEB, but the drawdown grows faster: return per unit of drawdown falls in every case
  except ONB overnight with a 1.5R trail (R/DD 13.0 vs 12.5), which fails the rule on the validation year (+26.1 vs +31.8R). No overnight or
  weekend version passes the frozen rule. Scaled to the same drawdown, production is as good or better.
- Weekend holding is the worst on risk (drawdown 2-3x) and is not allowed on FTMO funded Standard accounts.
- Only two variants pass the frozen rule, both SAME-DAY changes (still flat before the close): Relative Strength and Selective ORB V3 without
  their fixed target and with a 1.5R trailing stop from +1R. RS +84 -> +97R with lower drawdown; SEL +10 -> +27R on only 63 trades (thin).
- REPLACE (close the open trade when the EA signals again) helps MOM, hurts NEB and ONB versus SKIP.
- Not yet measured: the effect on the whole profile and FTMO pass / funded results (overnight trades stack with Nasdaq 5M and gold overnight
  risk; FTMO daily loss includes floating overnight gaps). Native MT5 confirmation needs code changes (trail input for RS / SEL).

## Addendum 1: exit optimisation with dev / validation / OOS (PLAN.md frozen first; opt.py, OPT.json, PICK.json)
27,328 exit settings (5,124-5,978 per EA): hold same day or overnight (time cap 1 / 3 / 10 days, skip or replace on a new signal, flat before the weekend),
target 1-5R / production / none, break-even at 1R, R trail 0.5-3R, ATR(14) M15 trail 1.5-6x, ATR(14) H1 trail 1-4x, each starting at +0 / 0.5 / 1 / 2R.
Picked on dev 2019-07-16 -> 2023-12-15 only (R / drawdown, plateau rule), gate = validation 2023-12-15 -> 2024-12-15, then OOS 2024-12-15 -> 2026-12-15 once.
Production settings reproduce the first screen exactly. OOS NOT pristine (seen in the first screen). Replay, not native MT5.

| EA | Version | Dev R / DD | Val R / DD | Val gate | OOS trades (/month, /day) | OOS R / DD |
|---|---|---|---|---|---|---|
| ONB | production | +50.2 / 9.7 | +31.8 / 7.4 | | 208 (8.7, 0.40) | +38.9 / 9.6 |
| ONB | overnight max 1 day, 3R target, BE 1R, 2R trail | +72.7 / 9.6 | +26.9 / 5.1 | PASS | 204 (8.5, 0.39) | **+42.9 / 7.3** |
| MOM | production | +54.1 / 9.0 | +5.9 / 4.2 | | 76 (3.2, 0.15) | +51.8 / 7.1 |
| MOM | same day, 5R target, 2 x ATR H1 trail | +48.1 / 7.0 | +7.6 / 4.3 | PASS | 76 (3.2, 0.15) | +49.0 / 6.7 (same R/DD) |
| MOM | best overnight (max 1 day, 4 x ATR H1 trail) | +58.2 / 8.9 | +3.2 / 10.1 | FAIL | 76 | +72.5 / 7.2 |
| NEB | production | +134.2 / 15.0 | +35.5 / 13.7 | | 278 (11.6, 0.53) | +66.9 / 13.3 |
| NEB | same day, 5R target, 3R trail from +0.5R | +149.8 / 15.1 | +39.1 / 11.2 | PASS | 278 | +66.5 / 14.7 (slightly worse) |
| NEB | best overnight (max 1 day, replace, 5R, 3R trail) | +151.7 / 18.3 | +45.8 / 19.9 | FAIL | 278 | +98.5 / 17.0 |
| RS | production | +36.9 / 12.8 | +16.2 / 4.5 | | 305 (12.7, 0.59) | +31.0 / 8.8 |
| RS | dev pick (overnight max 3 days, 1R target, 6 x ATR M15) | +45.1 / 8.9 | +14.2 / 5.3 | FAIL | 305 | +24.9 / 10.3 |
| SEL | production | +4.7 / 4.0 | +2.1 / 1.0 | | 9 (0.4, 0.02) | +3.6 / 0.1 |
| SEL | overnight max 1 day, replace, no target, 1.5R trail | +25.1 / 5.7 | +3.5 / 1.0 | PASS | 9 | +6.3 / 0.8 |

- ONB is the only clear improvement that survives the dev -> validation -> OOS chain: hold up to one night, keep the 3R target, stop to entry at +1R,
  2R trail. OOS +42.9R vs +38.9R with lower drawdown (validation earned less, but with lower drawdown).
- MOM / NEB picks pass validation but are no better on OOS; their overnight versions earn more on OOS but fail validation (drawdown doubles in 2024).
- RS: the dev pick fails validation -> keep production. The earlier same-day trail version (first screen, chosen after seeing all years) ranks 338th
  on dev, so its advantage is not something dev would have found.
- SEL: passes, but 8 validation and 9 OOS trades: too thin to trust.
- Top-50 dev settings: ONB all overnight, RS 39/50 overnight; MOM / NEB / SEL mostly same day. ATR H1 and R trails dominate; fixed targets rarely win.
- Not done: rolling walk-forward (pipeline stage 5), Monte Carlo, FTMO profile sim, native MT5 (needs code changes for overnight holds / trails).
