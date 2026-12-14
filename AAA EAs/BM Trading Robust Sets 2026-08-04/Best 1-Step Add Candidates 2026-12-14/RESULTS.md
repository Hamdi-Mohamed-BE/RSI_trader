# Best 1-Step: Nasdaq DI ON, roster cuts, website EA add-on screen (2026-12-14/15)

In-sample replay of native MT5 ledgers 2021-10-07 -> 2026-10-06, FTMO 1-Step $100k, 0.5% per trade, frozen engine (guard_a.py settings: floor buffer OFF,
rewards accepted). Challenge = Monte Carlo 1,000 paths + every weekday history start; funded = Monte Carlo 1,000 x 36 months. Not a forecast.
The 8 add-on EAs were picked from 26 on the same years (selection bias). Full tables + charts: Profile Book report, section "Update" (pages 14-17).
Data: UPDATE_RESULTS.json (update.py). Replay streams (INPUTS-*.json, ~20 MB each) are not in git: rebuild with `study.py build` / `combo.py build`
and `../Best 1-Step Nasdaq DI ON 2026-12-14/study.py build`.

## Decision applied
Nasdaq 5M DI filter default = ON in all Best 1-Step installers (guarded, no guard, Ready for FTMO, Setup). No EA added/removed. Not installed on any terminal.

## Challenge, guarded (MC pass <= 30/60/90/180 d, lost, median d)
| Version | EAs | Trades | /month | /day | Pass | Lost | Median d |
|---|---|---|---|---|---|---|---|
| Current (DI OFF) | 12 | 4,913 | 81.9 | 3.90 | 19.9 / 53.1 / 75.5 / 92.6% | 6.0% | 53 |
| DI ON | 12 | 4,602 | 76.7 | 3.65 | 18.5 / 54.4 / 76.3 / 93.5% | 4.7% | 53 |
| minus Selective (11) | 11 | 4,879 | 81.3 | 3.87 | 19.8 / 53.4 / 75.5 / 92.7% | 5.9% | 53 |
| minus Selective, RSI VWAP, 3WG (9) | 9 | 4,342 | 72.4 | 3.45 | 18.2 / 50.2 / 73.2 / 91.6% | 6.3% | 54 |
| minus Selective + FOMC, TT, ORB VP | 14 | 5,551 | 92.5 | 4.41 | 18.2 / 54.1 / 75.8 / 93.3% | 5.4% | 53 |
| DI ON base (no Selective) | 11 | 4,568 | 76.1 | 3.63 | 18.9 / 54.5 / 76.3 / 93.5% | 4.7% | 53 |
| DI ON base + 4 | 15 | 4,986 | 83.1 | 3.96 | 22.3 / 57.8 / 79.8 / 95.7% | 3.0% | 51 |
| DI ON base + 5 (+ ORB VP) | 16 | 5,290 | 88.2 | 4.20 | 23.2 / 58.7 / 80.5 / 95.4% | 2.9% | 50 |
| DI ON base + all 8 | 19 | 5,540 | 92.3 | 4.40 | 26.2 / 62.2 / 82.3 / 96.5% | 2.1% | 47 |

No guard (FTMO rules only): current 17.7 / 53.1 / 75.6 / 92.0%, lost 6.2%; DI ON base 20.3 / 54.7 / 76.0 / 93.5%, 4.5%; DI ON + 8 24.7 / 60.1 / 80.0 / 94.8%, 3.4%.

## Funded, guarded (MC 36 m): $/month alive, 3-y total median, lost 12 m / 36 m, history lost 12 m
Current $4,393, $98.0k, 30.4 / 68.0%, 33.8% | DI ON $4,471, $122.2k, 23.8 / 58.8%, 23.3% | DI ON base $4,438, $120.2k, 24.6 / 59.9%, 23.4% |
+4 $4,798, $143.6k, 20.6 / 52.2%, 23.4% | +5 $4,864, $146.9k, 20.5 / 51.7%, 5.2% | +8 $5,101, $168.7k, 13.6 / 39.1%, 27.6% |
11 EAs $4,351, $100.0k, 30.8 / 66.8% | 9 EAs $4,160, $83.4k, 33.2 / 70.2%.

## Same 5-year backtest (one path, 0.5% of current balance)
With guard (rewards incl.): current +$295.7k (PF 1.35, first FTMO touch 2024-02-28), DI ON +$289.7k (2024-02-20), +4 +$318.5k (2021-12-13), +5 +$313.8k (2024-02-19),
+8 +$339.6k (2023-07-11). No guard: current $4.79M, DI ON $5.17M, +4 $6.85M, +5 $8.48M, +8 $9.71M (PF 1.41 -> 1.45). A real FTMO account is lost at the first touch.

## Add-one screen (rule fixed before the runs)
Pass: 3WG momentum 930930100, XAU Squeeze, Month-End Flow, FOMC gold, US100 ORB NY M30, UK100 Monday dip, DMC Fresh US100, ORB Volume Profile.
Worst: LTA VP, XAU Weakness, XAU Slow Trend. See TABLE.md.

## Correlation (current profile)
Average pairwise 0.057 daily / 0.055 monthly; Nasdaq NY-open cluster (NEB, Morning Momentum, ONB, RS, Nasdaq 5M) 0.30-0.56 vs the rest; 23% losing months.
DI ON + 8: 0.031 / 0.032, 16.4% losing months.

## Caveats
3WG momentum module failed its 2019-21 holdout; XAU Squeeze 47 trades; FOMC gold has no MT5 EA (Python real-tick study). Nothing beyond the DI default is built.
