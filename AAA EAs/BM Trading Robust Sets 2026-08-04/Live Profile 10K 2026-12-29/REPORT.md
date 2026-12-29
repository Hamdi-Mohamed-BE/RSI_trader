# Live Profile 10K (Exness) - 2026-12-29

Owner: best profile for a $10k REAL Exness account, 1-3% risk per trade (dynamic 1% min / 3% max), high-return EAs since 2020,
lowest DD, growth since 2024, worst Monte Carlo, per-EA results, rules. Plan frozen first: `PLAN.md` (+ Addenda 1-2).

## Data and method
- 26 EAs = every EA in a live package, package EX5 + inputs unchanged (Nasdaq 5M EMA120 + SKIP, DI ON). Native MT5 Model 1 on Exness prices
  (USTEC / XAUUSD / USDJPY / DE30 24 h .exm1 copies; BTCUSD / ETHUSD broker symbols), 2020-01-01 -> 2026-12-19 (`run.py`, `native/`). 0 failed runs.
- UK100 Monday Dip NOT tested: the Exness UK100 broker symbol takes this week's holiday session table (every Monday "Market closed", 0 trades).
- Lanes (`lanes.py`): R from the initial stop, Exness commission added (USTEC 0.625 / XAUUSD 5.5 / USDJPY 2.5 per lot; DE30 0.625 ASSUMED), weekend / holiday flat, 5-min floating marks.
- Account replay (`sim.py`, `study.py`, `study2.py`): compounding % of closed balance, lots rounded down 0.01, all open stops <= 9% of balance, no new entries after a -6% closed day,
  max $2,500 risk per trade (Addendum 1: uncapped compounding reaches impossible sizes). Monte Carlo: weekly blocks, 2,000 paths, STRESS = -10% trades + U[0, 0.10R] extra cost.
- IN-SAMPLE: every EA was built / chosen with these years. 2024-26 was seen before. Not a forecast. Native Model 1 bars; live fills can be worse.

## EA selection (rule on 2020-23 only)
Gate: dev trades >= 60, R > 0, PF >= 1.20, >= +0.05R / trade, 3 of 4 years positive; ranked by R / DD; skip if daily correlation > 0.50 with a chosen EA.

| EA | Symbol | Trades 2020-26 | /month | /day | Win | PF | R 2020-26 | Max DD R | R since 2024 | PF since 2024 | $ in profile since 2024 (0.5%) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Nasdaq Efficiency Breakout | USTEC | 1,067 | 12.8 | 0.59 | 38% | 1.38 | +242.8 | 21.3 | +105.4 | 1.42 | $27,244 |
| USDJPY Breakout NYC | USDJPY | 1,733 | 20.7 | 0.95 | 45% | 1.29 | +234.8 | 34.1 | +101.3 | 1.30 | $24,517 |
| NQ Box A1 | USTEC | 907 | 10.9 | 0.50 | 22% | 1.33 | +162.2 | 30.4 | +58.9 | 1.27 | $16,996 |
| Overnight Bias ORB | USTEC | 753 | 9.0 | 0.41 | 50% | 1.42 | +131.6 | 9.0 | +73.4 | 1.62 | $18,089 |
| NQ Box B2 | USTEC | 463 | 5.5 | 0.26 | 33% | 1.39 | +122.6 | 16.8 | +10.6 | 1.08 | $6,744 |
| USDJPY London Open | USDJPY | 654 | 7.8 | 0.36 | 49% | 1.58 | +110.2 | 9.9 | +57.5 | 1.75 | $9,257 |
| USDJPY Gotobi | USDJPY | 487 | 5.8 | 0.27 | 57% | 1.70 | +97.1 | 8.6 | +42.9 | 1.60 | $9,360 |
| Gold Breakout QL (Together) | XAUUSD | 1,061 | 12.7 | 0.58 | 45% | 1.49 | +92.2 | 8.2 | +40.6 | 1.54 | $9,220 |
| Relative Strength | USTEC | 988 | 11.8 | 0.54 | 52% | 1.27 | +86.1 | 12.8 | +46.9 | 1.33 | $9,182 |
| Gold Donchian Scalper | XAUUSD | 224 | 2.7 | 0.12 | 61% | 1.55 | +46.8 | 6.3 | +20.0 | 1.56 | $4,548 |
| EMA3 | XAUUSD | 277 | 3.3 | 0.15 | 55% | 1.34 | +27.8 | 8.1 | +16.8 | 1.42 | $3,423 |
| DAX 5am Box | DE30 | 262 | 3.1 | 0.14 | 54% | 1.63 | +23.7 | 2.6 | +15.6 | 1.82 | $4,353 |

Not chosen (2020-23 gate or correlation): Morning Momentum (+119.4R, corr 0.57 with Efficiency Breakout), Noise Band (+115.8R, corr 0.56), USDJPY Breakout Daily (+191.7R, corr 0.69 with NYC),
Nasdaq 5M (+150.6R, dev PF 1.197), Range Breakout gold (+134.4R, dev PF 1.19), NightFollow B (+94.6R, dev avg < 0.05R), BTC Gold Breakout, ETH 30D (51 dev trades), FOMC gold, ORB VP VC,
XAU RSI VWAP, Selective V3, US100 ORB NY M30 (all fail the dev gate).

## Profile (12 EAs) in R
| Window | Trades | /month | /day | Win | PF | R | Avg R | Max DD R |
|---|---|---|---|---|---|---|---|---|
| 2020-01-01 -> 2026-12-19 | 8,876 | 106.2 | 4.9 | 44.2% | 1.38 | +1,377.9 | +0.155 | 37.2 |
| 2024-01-01 -> 2026-12-19 | 3,818 | 107.3 | 4.9 | 44.3% | 1.39 | +589.8 | +0.154 | 37.2 |
The 37.2R drawdown is Jan-Feb 2024: NQ Box A1 -14.7, Efficiency Breakout -11.5, NQ Box B2 -8.2, Overnight Bias ORB -7.0 (Nasdaq EAs losing together).

## $10k from 1 Jan 2024 (Exness, compounding, floating equity)
| Risk | End balance | Max floating DD | Max closed DD | Lowest equity | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| **0.5% (pick)** | **$152,933** | **17.6%** | 17.1% | **$8,609** | +178% | +121% | +149% |
| 1% | $808,137 | 33.0% | 32.5% | $7,277 | +599% | +350% | +157% |
| dynamic 3% -> 1% (DDL) | $1,047,730 | 39.9% | 37.2% | $6,819 | +1,375% | +275% | +89% |
| 3% | $1,257,349 | 61.5% | 60.9% | $4,693 | +3,299% | +125% | +65% |
Other schemes (`RESULTS.json`, `RESULTS2.json`): 2% DD 56.9%, TIER (3/2/1% by EA) DD 66.4%, TIER_DDL DD 38.3%; per-symbol 3% cap changed almost nothing.
$2,500 per-trade cap binds above $250k (1%) / $500k (0.5%), so later % returns are lower.

## Monte Carlo, 3 years from $10k (2,000 paths)
| Risk | Median end | p5 end | WORST end | P(< $10k) | Median max DD | p95 max DD | WORST DD | WORST lowest equity |
|---|---|---|---|---|---|---|---|---|
| 0.5% BASE | $148,441 | $64,978 | $21,611 | 0.0% | 17.3% | 25.5% | 40.2% | $6,971 |
| 0.5% STRESS | $48,523 | $22,093 | $9,405 | 0.1% | 21.3% | 32.6% | 54.2% | $4,849 |
| 1% STRESS | $183,932 | $38,874 | $7,028 | 0.2% | 38.5% | 55.9% | 80.1% | $2,212 |
| DDL 3%->1% STRESS | $256,884 | $30,822 | $6,267 | 0.2% | 43.9% | 60.0% | 82.2% | $2,170 |
| 3% STRESS | $585,370 | $55,102 | $1,320 | 0.8% | 64.3% | 88.6% | 98.8% | $171 |
Choice gate (STRESS p95 DD <= 40% and P(< $10k) <= 10%): only 0.5% passes. No 1-3% scheme passes, with or without the per-symbol cap.

## Live profile rules (recommended)
1. 12 EAs above, each on its own chart, package inputs unchanged.
2. Risk 0.5% of CLOSED balance per trade to the initial stop; lots rounded down; 0.01 lot only if <= 1.5x target.
3. All open stops together <= 9% of balance (cut to fit, else skip). No new entries after a -6% closed day.
4. Max $2,500 risk per trade (scale-out limit).
5. Weekend / holiday flat ON.
Not built: no installer exists for this roster or for rules 3-4 (the no-guard packages have no open-risk / daily-stop cap). Needs a build + native parity before live use.

## Limits
- In-sample selection; 2024-26 viewed before. Model 1 bars, Exness spreads in bars; live slippage not modelled except in STRESS.
- Exness DE30 commission assumed. Margin / leverage not modelled. UK100 not tested this week.
- Compounding to six figures assumes the edge and fills stay the same at much larger size.

Graphs: `graphs/1_EA_CUMULATIVE_R.png`, `2_PROFILE_FROM_2024.png`, `2_PROFILE_FROM_2020.png`, `3_PROFILE_PER_YEAR.png`, `4_MONTE_CARLO.png`.

## Owner decisions 2026-12-29 (after the report): + Nasdaq 5M, risk = dynamic 1-3% (DDL)
Nasdaq 5M added by owner (it failed the 2020-23 gate at PF 1.197). DDL chosen by owner against the gate (DDL fails it: STRESS p95 DD 64.6%).
`study3.py` -> RESULTS_NAS.json, `per_year_ddl.py` -> PER_YEAR_DDL.json, `EXTREMES_R.json`, graphs in `graphs_nas_ddl/` (DDL) and `graphs_nas/` (0.5%).

| Profile | Trades 2020-26 | /month | /day | Win | PF | R | Max DD R | R since 2024 |
|---|---|---|---|---|---|---|---|---|
| 12 EAs | 8,876 | 106.2 | 4.9 | 44.2% | 1.38 | +1,377.9 | 37.2 | +589.8 |
| 13 EAs (+ Nasdaq 5M) | 10,191 | 121.9 | 5.6 | 44.6% | 1.37 | +1,528.4 | 49.2 | +683.7 |

$10k, 13 EAs: from 2024 DDL $1,240,699, max floating DD 45.3%, lowest equity $6,406 (0.5%: $232,274 / 23.1% / $8,170); from 2020 DDL $3,108,186, DD 41.7%.
MC 3 y DDL: BASE median $1,084,392, p5 $461,483, worst $39,286, p95 DD 51.4%; STRESS median $273,504, p5 $30,451, worst $6,375, p95 DD 64.6%, worst DD 84.5%, worst lowest equity $1,604.

DDL, each year fresh from $10k (13 EAs): 2020 +246.5% (DD 39.9%), 2021 +641.8% (36.7%), 2022 +4,665% (28.8%), 2023 +303% (36.7%), 2024 +1,466% (45.3%, low $6,406),
2025 +657% (33.6%), 2026 +1,355% to 19 Dec (34.8%). Best / worst (R, size-independent, 13 EAs): year 2022 +317R / 2023 +148R; month 2024-07 +72.5R / 2020-12 -23.0R;
week of 2024-12-16 +43.6R / week of 2021-01-25 -16.2R; day 2026-09-21 +24.2R / 2024-06-27 -8.6R; trade +14.96R USDJPY Breakout NYC 2020-11-09 / -1.09R Donchian 2023-08-23.
DDL in % (fresh years): month +161.0% (2022-04) / -21.0% (2020-12); week +94.5% (2024-12-16) / -18.8% (2023-10-16); day +43.6% (2023-01-23) / -11.1% (2025-06-04).
