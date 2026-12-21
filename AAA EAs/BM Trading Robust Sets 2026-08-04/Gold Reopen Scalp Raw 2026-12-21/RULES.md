# Gold 18:00 NY reopen scalp - RAW, frozen 2026-12-21 before any run (rules source: RULES_EXTRACTED.md; discretion replaced by fixed numbers below)

## Mechanical rules (Exness XAUUSD, every tick based on REAL ticks, New York clock with US DST, tester server = UTC)
Exness gold's daily break is 16:57-18:00 NY (checked on the 2026 M1 bars), so the reopen = the first tick at/after 18:00 NY (Sunday to Thursday evenings).
1. P0 = mid of the first tick after the reopen. K = 0.05% of P0 (about $2 at $4,000 = 20 futures ticks) - assumption for "explosive tick move".
2. Trigger window 120 s: the first time the mid is >= K away from P0, enter at market in that direction (1 unit).
3. Add: if the trade is >= K in profit within 30 s of its entry, add 1 more unit once (same lots).
4. Exit (whole position, one go): the mid falls K from the best mid since entry (a trailing K; at the start this is a stop K behind the entry mid), or 75 s after that entry (longest hold in the video 74 s).
5. If that first trade closes at a LOSS: reverse at once (1 unit, opposite side, same rules 3-4). If the reversal also loses or after any winning trade: done for the day. Max 2 directions a day.
6. Size: 1 unit risks 1% of the balance over the distance K (lots rounded down). 1R = 1% of balance. The add doubles exposure (a session can lose more than 1R; gaps and spread can exceed K).
7. No spread filter, no news filter. Costs = the real recorded spread (Exness standard, no commission).

## Run (one native run, the raw version only)
GRS_MAIN: 2026-01-02 -> 2026-12-19 (all real ticks; Exness real tick history starts 2026-01), $10k, 150 ms delay. Results per trade and per session (day), R first then %.
Not run unless asked: other K values, no-add version, random-direction control, older history (would need Dukascopy ticks).

Addendum 1 (owner, 2026-12-21): full-history check = tick replay (replay.py) on Dukascopy real ticks of the 18:00-19:00 NY hour; results reported from 2020-01-01 only (owner rule). Pre-2020 sessions (2016-2019) were seen in a partial run (-505.9R over 2016 -> mid 2018) and are excluded.
