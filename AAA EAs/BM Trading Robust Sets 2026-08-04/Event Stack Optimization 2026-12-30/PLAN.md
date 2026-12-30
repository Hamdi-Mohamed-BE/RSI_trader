# Event Stack optimisation (frozen 2026-12-30, before any search result)

Owner: "merge all 5 together and try the possible combinations and settings into 1 EA and see the results". The raw stack (Event Stack Raw 2026-12-30)
was not put through the raw gates; this is an owner-requested exploratory optimisation (PIPELINE stage 5, incl. the 5.2a exit grid, two passes).
Data = the raw study's (US100.h20 M1 bid bars, FTMO-level, spread from the bars, FTMO swap long -7.10 / short +0.26 $ per 1-point lot per night, Friday x3).
Split (data_split rule, end 2026-12-19 excl.): development 2020-01-01 -> 2023-12-19, validation -> 2024-12-19, OOS -> 2026-12-19 (OOS looked at once, after the pick).

## Pass A - structure (every combination)
Each of the 5 legs takes one of 7 states: OFF, or LONG / SHORT x 3 timings (a = the raw rule):
- E1 pre-FOMC: a) day before 15:55 -> statement day 13:55 NY; b) day before 15:55 -> statement day 09:30; c) statement day 09:30 -> 13:55.
- E2 expiry day: a) day before 15:55 -> expiry 15:55; b) expiry 09:30 -> 15:55; c) day before 15:55 -> expiry 09:30.
- E3 day after expiry: a) 09:30 -> 15:55; b) expiry 15:55 -> next day 09:30; c) expiry 15:55 -> next day 15:55.
- E4 Monday (first trading day of the week): a) 09:30 -> 15:55; b) previous week's last day 15:55 -> Monday 09:30; c) 09:30 -> 12:00.
- E5 weak close: a) week closed below the prior week (15:55 prices): last day 15:55 -> next day 15:55; b) same signal -> next day 09:30;
  c) any day whose 15:55 price is in the bottom 20% of its 09:30-15:55 range: 15:55 -> next day 15:55.
7^5 - 1 = 16,806 combinations, no stop / target (as raw), $100k notional per leg, 1R = 1% move.
Score (dev only): mean rank of PF and R/DD among combinations with >= 2 trades / month and PF >= 1.10 and R > 0. Plateau: >= 70% of the one-step
neighbours (one leg's state changed to an adjacent state: OFF <-> any, timing a/b/c within a direction, direction flip with same timing) profitable in dev,
median PF >= 1.05. Top-3 plateau combinations -> pass B.
## Pass B - exits (5.2a), applied to every active leg of a pass-A finalist; the leg's time exit stays
stop: none / 0.5 / 1.0 / 1.5 / 2.0 % of price / 0.5 / 1.0 x daily ATR14; target: none / 0.5 / 1 / 1.5 / 2 / 3 R (R = the stop distance, or 1% of price
without a stop); break-even off / +0.5R; trail none / 1R behind the best price from +0.5R / from +1R / chandelier 3 x H1 ATR14 from entry. 7 x 6 x 2 x 4 = 336 per finalist.
## Pick, gates
Finalists (3 structures x their best-dev plateau exit set + the structure without exits) -> validation: pick = best validation R/DD that beats the raw
stack's validation R/DD and has validation R > 0. Else NO_IMPROVEMENT (keep raw = not tradeable). Stage 6 on the pick: walk-forward (rolling 3y/1y over
the pass-A combinations, p <= 0.10), three-way Monte Carlo, 2x cost. Results tables show trades, trades / month and trades / day. If a pick qualifies it is built
as ONE MQL5 EA (all legs, one chart) and confirmed natively on US100.h20; otherwise the merged EA is not built.
Python M1 replay (spread from the bars; stop / target first-touch on M1 bars, stop first when both are inside one bar, gaps fill at the bar open).

## Addendum A (2026-12-30, before any result of this addendum) - "keep trying more ideas to meet his stats"
Owner: try more readings of the 5 events to reach the reel's stats (PF >= 1.7, win >= 68%, 7 of 7 years positive, >= $39k per NQ contract per year).
This is a REVERSE-ENGINEERING FIT on 2020-01-01 -> 2026-12-19 (all of it is searched), so its in-sample numbers are NOT evidence. The only test is the
never-used 2017-01-01 -> 2019-12-31 history (Dukascopy US100 M1, CalyxOOS/US100_duka1720_m1.bin, same costs), looked at ONCE for the final fit.
Wider leg space (each LONG or SHORT):
- E1 pre-FOMC: entry {t-2 15:55, t-1 09:30, t-1 15:55} x exit {t 09:30, t 13:55} (BIS WP 1079: the drift moved to day t-2 after 2011).
- E2 expiry: frequency {monthly 3rd Friday, every Friday (weekly options)} x window {Thu 15:55 -> Fri 15:55, Fri 09:30 -> 15:55, Fri 09:30 -> 12:00, Fri 12:00 -> 15:55}.
- E3 after expiry (next trading day after E2's expiry, same frequency choice made independently): {09:30 -> 15:55, 09:30 -> 12:00, prior 15:55 -> 09:30, prior 15:55 -> 15:55}.
- E4 Monday: {09:30 -> 15:55, 09:30 -> 12:00, 12:00 -> 15:55, Fri 15:55 -> Mon 09:30} x condition {any, Friday up, Friday down} (Abraham & Ikenberry).
- E5 weak close: signal {week down, day down, day down > 1%, close in bottom 20% of the day's range} x hold {next 09:30, next 12:00, next 15:55}.
- Every leg variant x trend filter {none, daily close above SMA200, below SMA200} x exit {time only, take-profit +0.25% / +0.5% / +1.0% of price}
  x protective stop {none, 1% of price}. R = 1% move on $100k (as raw).
Step 1: per leg keep the 5 variants with the best "stats score" on 2020-26 among those with >= 20 trades and PF >= 1.3 (score = min(PF/1.7,1.5) + min(win/68,1.2)
+ positive years/7). Step 2: every combination of {OFF + those 5} per leg (6^5 - 1 = 7,775). Fit target: PF >= 1.7, win >= 68%, 7/7 positive years,
NQ $/contract/year >= 39,000; among those, the one with the most R per drawdown; if none meets all four, the one closest (same score + $ ratio capped at 1).
Step 3: run the fit unchanged on 2017-2019 (and report it next to the raw stack and the earlier pick on 2017-2019).

## Addendum B (2026-12-30, before any result) - FTMO-only test + overfitting checks of the Addendum A best fit (owner)
The fit (FIT.json 'fit') is fixed; nothing is re-tuned except inside check 2 / 3, which re-run the WHOLE Addendum A selection procedure.
1. FTMO prices only: CalyxFTMO2/US100_m1.bin (FTMO US100, 2021-01-21 -> 2026-12-24); test window 2021-02-01 -> 2026-12-24 (the SMA200 filter needs 200 FTMO
   days, so filtered legs start ~Nov 2021 - disclosed). Same costs. (The fit itself used FTMO after 2021-09-20 and Dukascopy shifted to FTMO before.)
2. Procedure walk-forward: run the Addendum A selection on 2020-01-01 -> 2023-12-31 only, then trade the chosen combination unchanged on 2024-01-01 -> 2026-12-19.
3. Random-calendar control (30 seeds, seed 20261230+k): the same selection procedure on 2020-26, but every event calendar replaced by random trading days
   (FOMC: same count, random days with a prior day; monthly expiry: one random trading day per month; weekly: one per week; Monday: a random day per week;
   weak-close signals: random days, same count per signal type). Count combinations meeting all four claims and record the best fit's stats. If random
   calendars reach the claims about as often as the real one, the claim-level stats are a product of the search, not of the events.
4. Neighbour sensitivity: change one thing at a time in the fit (each take-profit / stop one grid step, each time window to its nearest alternative, each trend
   filter on/off, drop each leg) -> all-period stats on 2020-26.
5. Deflated Sharpe ratio (Bailey & Lopez de Prado 2014) of the fit with N = 7,775 trials, trial Sharpe variance from all 7,775 combinations (per-trade R).
Verdict: OVERFIT if check 2's chosen version loses its claim-level stats out of sample AND check 3 random calendars meet the claims in >= 20% of seeds, or DSR < 0.95.
