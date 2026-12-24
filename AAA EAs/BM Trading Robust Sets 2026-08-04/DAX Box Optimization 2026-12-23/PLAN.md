# DAX 5 a.m. box breakout - stage 5 optimisation PLAN (frozen 2026-12-23, before any search)
Owner 2026-12-23: "optimize it maybe use better trailing stops or something and show its new results". Raw: `DAX 5am Box Raw 2026-12-23/` MAIN (MT5 Model 1, DE30.exm1): 262 trades +23.7R
PF 1.64, dev / val / OOS +8.1 / +4.8 / +10.8R, val R/DD 3.43.
Data: the same read-only Exness DE30 M1 bid bars + bar spread (2019-07-16 -> 2026-12-18), Frankfurt clock (EU DST), D1 = UTC days, ATR(14) on M15 (simple mean of TR, MT5 iATR).
1R = the money at risk to the initial stop (risk-sized). Costs: ask = bid + bar spread; commission $0.623 per lot (lots = $100 / (stop points x $1.10 per point per lot)).
Split (data_split): dev 2020-01-01 -> 2023-12-19, validation -> 2024-12-19, OOS -> 2026-12-19 (OOS looked at once, after the decision).
Engine parity gate: raw MAIN within 5% of MT5 R and >= 95% same days / sides, else stop.
Intrabar path: bearish M1 bar O-H-L-C, bullish O-L-H-C; a level already passed at the bar open fills at the open (lesson of the LW fill bug); trail updated at bar close.
Search space (one trade a day):
- box start: 08:00 / 09:00 / 09:30 Frankfurt; box length: 15 / 30 / 60 / 90 / 120 min
- signal: the M15 close at a fixed time / the FIRST M15 close beyond the box after the box / the first M5 close beyond the box after the box
- signal time (fixed) or last signal time (first-close modes): 10:30 / 11:00 / 11:30 / 12:00 / 13:00 / 14:00
- trend filter: off / D1 EMA 10 / 20 / 50 (yesterday's close vs EMA)
- skip day: none / Monday / Tuesday / Wednesday / Thursday / Friday
- stop: 1 / 2 / 3 / 5 / 7 x ATR(M15) / the opposite side of the box / the middle of the box
- target: none / 1 / 1.5 / 2 / 3 / 4 / 6 R
- management: none / breakeven after +0.5R / breakeven after +1R / ATR trail 1, 2 or 3 x ATR(M15) after +0.5R / after +1R
- exit time: 13:00 / 15:00 / 16:00 / 17:00 / 17:30 / 20:00 Frankfurt
- direction: both / long only / short only
Stage 1: one-dimension sweeps from raw. Stage 2: full factorial of the top 2 values per dimension. Dev score: mean of PF rank and R/DD rank among configs with >= 2 trades / month and
PF >= 1.10. Top 3 -> plateau (>= 70% of one-step neighbours profitable in dev, neighbour median PF >= 1.05). Validation pick: val R > 0, PF >= 1.10 and val R/DD above raw's 3.43
(equal or lower = NO_IMPROVEMENT, keep raw). Pick only: OOS once, walk-forward (3 y train / 1 y test, pre-OOS, 2,000 blind runs, p <= 0.10), MC, 2x cost, NATIVE MT5 confirmation
(the engine number is not reported as the result until MT5 confirms it).

## Addendum 1 (2026-12-23, parity, BEFORE any search)
First parity: engine +27.7R vs MT5 +23.7R (262 / 262 same days): the bar spread was scaled x 0.01; MT5 fills show DE30 point = 0.1 (fill = bar open + spread x 0.1). Fixed in prep.py:
engine 262 trades +24.2R vs MT5 +23.7R (2.1%), 262 same days, median day diff 0.002R = PASS. Invalid combinations (signal before the box ends, exit before the signal) return no trade.
