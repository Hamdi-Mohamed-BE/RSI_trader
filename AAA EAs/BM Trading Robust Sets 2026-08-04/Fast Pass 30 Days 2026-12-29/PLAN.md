# Fast Pass 30 Days (2026-12-29) - FROZEN before any result

Owner: "can you find a profile build that passes within 30 days with 40%+ pass rate! just studying that option" + "even 1 EA with high risk per trade up to 2.5% even per trade 1 trade a day".
Research only. Nothing built, installed or pushed.

## Account
FTMO 1-Step $100k: +10% target, 3% daily loss, 10% trailing max loss (never locks), best day <= 50% of profit. Engine = Best Profile Search sim.py
(installed guard NEW_US2 replay + Gold Breakout / USDJPY pending reservations) with the hardstop.py switches + challenge risk / open-risk cap patches. Challenge only (funded not part
of the objective; final picks also get the funded run at 0.5% for context). Every weekday start 2022-01-03 -> 2025-12-15 (1,030), 365-day horizon.

## Data (pool, FTMO prices 2022-01-03 -> 2026-12-15, weekend / holiday flat, R from the initial stop)
- 14 Steady EAs = INPUTS-STD_OLD_NAS (FTMO real swaps) + Gold NightFollow B (INPUTS-STD_NEW)
- 8 more from FTMO vs Exness All EAs native/<key>-FTMO (FTMO prices, Exness-cloned swaps = assumption): USDJPY Breakout NYC, USDJPY Breakout Daily, NQ Box A1, Noise Band,
  EMA3, Relative Strength, US100 ORB NY M30, FOMC Gold. Commission FTMO: XAU 6 / USDJPY 5 / US100 0 per lot round trip.

## Splits (data_split rule, start dates)
dev = 2022-01-03 -> 2023-12-31, validation = 2024 starts, OOS = 2025 starts (data to 2026-12-15). All EAs were built / viewed on this history -> in-sample, not untouched.

## Search
A. Single EA: each of the 23 EAs, ONE trade a day (first entry per UTC day), challenge risk 1.0 / 1.5 / 2.0 / 2.5%; guard: open cap = max(2.5%, risk), daily reserve 2.8%,
   latch 2.8%, 7/3 off, best-day stop 4.9%.
B. Profiles: current Steady (14), 26 Dec Steady (13), whole pool (23) x challenge risk 0.5 / 0.75 / 1.0 / 1.25 / 1.5% x caps {installed: open 2.5% / reserve 2.5% / latch 2.5%,
   7/3 off; wide: open 5% / reserve 2.8% / latch 2.8%, 7/3 off}.
C. Backward elimination from the best B on dev (drop one EA at a time while the dev objective improves).

## Objective (dev starts)
Maximise pass <= 30 days, subject to challenge lost (365 d) <= 25%. Tie -> lower lost. Pick = the best over A, B, C. Then report validation and OOS once.
Every table shows pass <= 30 / 60 / 90 / 180 d, lost, median days, trades / month / day.
Target: pass <= 30 d >= 40%.

## Addendum 1 (2026-12-29, owner "keep searching"; written after stage B results were seen, before stage C)
Stage B showed risk >= 1% is slower (daily reserve / best-day stop halt trading) and wider caps help. Stage C:
C1. Cap grid on dec13 and pool23: challenge risk 0.5 / 0.75%; open-risk cap 5% / 8% / none; daily reserve + latch 2.8% / 2.9% (FTMO limit 3%);
    guard best-day stop 4.9% (installed) / off (FTMO's 50% best-day rule still applies to the pass: a bigger day just needs more total profit). 7/3 off. 48 variants.
C2. Backward elimination from the best C1 variant (same objective, dev starts only): each round drop the EA whose removal raises dev pass <= 30 d most while dev lost <= 25%;
    stop when no removal helps. Then validation / OOS / all starts once for the final.
Objective and lost limit unchanged. Results -> RESULTS_C.json (stage A/B stay in RESULTS.json).

## Addendum 2 (2026-12-29, owner "try all EAs with all possible risk per trade to find the best one"; before any D result)
D1. Every EA alone, ALL its trades (no one-a-day limit), challenge risk 1 / 1.5 / 2 / 2.5 / 3%, caps as stage A (open max(2.5%, risk), reserve / latch 2.8%).
D2. Per-EA risk search on all 23 EAs: each EA's risk in {0 (off), 0.25, 0.5, 0.75, 1.0, 1.5}%, caps = best C1 variant (by the PLAN objective).
    Start: every EA at 0.5%. Coordinate ascent on dev starts: one EA at a time (fixed order = pool order), try every level, keep the best dev pass <= 30 d with dev lost <= 25%
    (ties -> lower lost, then the current level); two full passes or stop earlier if a pass changes nothing. Then validation / OOS / all starts once.
    Simplification (disclosed): pending-order reservations for Gold Breakout / USDJPY Breakout pairs scale with the largest risk factor among those EAs.
Objective and lost limit unchanged. Results -> RESULTS_D.json.
