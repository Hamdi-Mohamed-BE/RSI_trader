# Trade priority system for Steady (frozen 2026-12-30, before any result)
Owner: "trade priority system ... when a signal comes from the best EAs we close some of the active EAs and run it instead, even close trades on other symbols".
Rule: when the guard would refuse or shrink a signal for lack of room (2.5% open-risk cap / 2.5% daily reserve / symbol cap), and the signal's EA ranks higher
than one or more OPEN positions' EAs (any symbol), close those lower-ranked positions at the current 5-minute mark, lowest rank first (commission charged),
one at a time, until the signal fits at full size; if it still does not fit, the normal shrink-to-fit applies. Everything else = installed Steady one-click guard.
Ranking (no hindsight on the test years): each EA's average R per trade in the Steady stream over 2022-01-03 -> 2023-12-31 only.
Variants: P0 installed (control); P1 close any lower-ranked position; P2 close only lower-ranked positions that are losing (mark <= 0); P3 close only lower-ranked
positions that are in profit (lock the gain).
Test: FTMO 1-Step $100k 0.5%, every weekday start 2022-01-03 -> 2025-12-15 (all starts; 2024-25 starts are after the ranking window), funded 3 y, payout every 30 d,
+ single paths from 2022 and 2026. Better = higher funded 3-year mean AND not more challenges / funded accounts lost, in all starts AND in 2024-25 starts.
Engine = side.py (Best Profile Search sim.py + Profiles Swap hardstop.py patches). In-sample stream (FTMO prices); marks every 5 min (closes slightly later than live).
