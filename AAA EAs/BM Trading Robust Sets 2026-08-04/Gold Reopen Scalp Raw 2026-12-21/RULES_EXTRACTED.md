# Rules extracted from h52a9zFp1d8 (IQ Capital "trader 315" case study) - 2026-12-21, NOT TESTED
Prop-firm marketing video (firm's own trader, $10 50K challenge -> $10,627 in 21 days). Data, not evidence.

| Item | Rule (as described) |
|---|---|
| Market | Gold futures only (MGC / GC), 1-minute chart |
| Time | Only at the 18:00 New York reopen after the daily maintenance break (17:00-18:00 NY), entries within ~2 minutes of 18:00 |
| Direction | Watch the first few seconds; enter in the direction of the first explosive tick move ("tick travel"), small size. No indicators / order flow |
| Winner | If in profit and the move continues: add size within ~30 s (sometimes about double) |
| Loser | If price rejects the first direction: exit at once (usually < 30 s) and reverse with small size |
| Second loser | If the reversal also fails: done for the day (max 2 directions a day) |
| Exit | Whole position closed in one order when momentum stops; no fixed target / stop given; longest hold 1 min 14 s |
| Discretion | Size of "explosive", add size and exit timing are discretionary (the video says so) |
| His record | 21 days: per order 68 wins / 18 losses, avg RR 9.68; per session 15 wins / 7 losses, ~17:1 win/loss |

Notes for a test: a 22-session sample; the edge depends on fills in the first seconds of the reopen, where CFD spreads are widest
(our XAU news real-tick study: stop fills ~1.3R worse than the level). Needs REAL ticks around 18:00 NY (Exness real ticks only from 2026-01; Dukascopy XAU ticks available).
