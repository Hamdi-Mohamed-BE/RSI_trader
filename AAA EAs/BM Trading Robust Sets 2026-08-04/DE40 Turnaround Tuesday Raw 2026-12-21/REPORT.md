# G10 Turnaround Tuesday DE40 - raw test (2026-12-21) - PASSES the raw gate

Rules: RULES.md (frozen before the runs). Exness DE30 (DAX 40): Monday 02:05-15:55 NY buy at market the first time the bid is below the D1 SMA(40), $10k notional,
no stop / target, close Tuesday 15:55 NY. New EA `EA/Turnaround Tuesday Research EA.mq5`. Native MT5 Model 4, 150 ms, $10,000, 2019-07-16 -> 2026-12-19
(real ticks from 2026-01, generated before). 1R = $100 (1% of the starting balance; no stop, fixed notional).

| Window | Trades | /month | /day | R | PF | Win % | Closed DD R | Worst day R |
|---|---|---|---|---|---|---|---|---|
| All 2019-07 -> 2026-12 | 161 | 1.81 | 0.083 | +64.4 | 1.86 | 60.9 | 7.5 | -5.2 |
| Development -> 2023-12-19 | 100 | 1.88 | 0.086 | +36.4 | 1.65 | 57.0 | 7.5 | -5.2 |
| Validation 2024 | 15 | 1.25 | 0.058 | +2.3 | 1.42 | 53.3 | 2.2 | -1.4 |
| OOS last 2 years | 46 | 1.92 | 0.088 | +25.8 | 2.84 | 71.7 | 4.6 | -3.0 |
| Last 12 months | 27 | 2.25 | 0.104 | +21.3 | 4.95 | 77.8 | 3.0 | -3.0 |

R per year: 2019 (Jul-) 0.0, 2020 +16.2, 2021 +5.5, 2022 +8.3, 2023 +6.4, 2024 +2.3, 2025 +4.5, 2026 +21.3 (every full year positive).
Native return +64.4%, equity DD 13.9% (MT5 relative; the trade has no stop, so floating loss is larger than closed DD 7.3%); Sharpe 0.91; 64% of months profitable;
max loss streak 5; avg win +1.43R / avg loss -1.19R. Costs: swap -$455, total costs -$512 vs net +$6,442. Entries: 141 of 161 within the first two hours (Monday
opens below the SMA).

| Control | Trades | /month | R | PF |
|---|---|---|---|---|
| Tuesday entry -> Wednesday | 166 | 1.86 | +49.6 | 1.55 |
| Wednesday -> Thursday | 168 | 1.88 | +6.8 | 1.07 |
| Thursday -> Friday | 169 | 1.90 | -34.5 | 0.74 |
| Monday, no SMA condition | 376 | 4.22 | +61.2 | 1.35 (validation -4.5R) |

Random-entry control (200 copies, same entry time / holding on random days, price only): p 0.005 PASS. Three-way MC resample red 0.3%, randomize 0.0% PASS.
Cost stress 2x costs +59.3R PASS. Without the 5 best days +31.8R PASS. Buy & hold DE30 price only: all +106% DD 42%, OOS +27%, last 12 m +5.4%.
Rejected requests in the Wednesday / Thursday controls = close retries on the 2025-06-22 data-gap weekend (market closed); MAIN had none.

Gate: ALL raw checks pass. Caveats: validation year only 15 trades (+2.3R); the Tuesday control is also strong (+49.6R), so part of the edge is "buy a DAX dip early in
the week", not Monday alone; no stop (worst trade -5.2R = a -5% DAX move on $10k notional); last 12 months are the best period (hindsight risk).
Earlier: BM Trading's free Turnaround Tuesday EX5 on DE30 PF 2.38 (`BM Trading Free EAs 2026-12-01/`), and TT US30/USTEC/DE30 added to Best 1-Step in sim only
(2026-12-01: 1-Step 0.75% 93.1 -> 91.1%, needs a clean-room EA). This study's EA is that clean-room EA for DE30.
Verdict: RAW PASS. Survivor for stage 5 / profile sim only with owner approval. Nothing optimised, installed or pushed.
