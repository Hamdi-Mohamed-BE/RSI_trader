# Edgeful "$ES IB breakeven" (algo 3 of 7) raw test - frozen 2026-12-22, before any run

Source: owner-pasted edgeful carousel (page 4/8): ES, London 03:00-11:00 ET, 15-min IB 03:00-03:15, 5m candles, 2 contracts; entry 10%-15% beyond the IB edge,
entry cutoff 04:30 ET; TP1 25%-35% of IB; stop moves after a 50%-95% trigger. Initial stop NOT given. Claim: 78 trades, 69.2% win, PF 2.33, +$9,913; holdout 12 trades, 66.7%, PF 2.12.

## Our frozen version (middle of each range; gaps filled by declared assumptions, as in the NQ ORB breakeven test)
- Exness US500 CFD, NY clock with US DST. IB = high / low of the M1 bars 03:00-03:14 NY (skip if fewer than 12 bars).
- At 03:15 NY: buy stop at IB high + 0.125 x IB, sell stop at IB low - 0.125 x IB; first fill cancels the other; one trade a day; unfilled orders deleted at 04:30 NY.
- ASSUMED initial stop = the opposite side of the IB (1.125 x IB from the entry). Target 0.30 x IB from the entry for the whole position (the card describes TP1 only).
- ASSUMED breakeven: the 50-95% trigger is read as 72.5% of the way to the target; then the stop moves to the entry. Open trade closed at 11:00 NY.
- 1% of balance to the stop, lots rounded down; 1R = initial stop risk. Native Model 4, 150 ms, $10,000, 2020-01-01 -> 2026-12-19. MAIN first; drop if bad.
