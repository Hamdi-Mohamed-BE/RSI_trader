# Edgeful "$NQ ORB breakeven" (algo 1 of 7) raw test - frozen 2026-12-22, before any run

Source: owner-pasted edgeful carousel (page 2/8). Their rules (optimizer ranges, Jun 17 -> Dec 17 2026, NQ futures, 1 contract, $2,950 max risk):
London 03:00-11:00 ET; 10-min ORB from 03:00; 5m candles; enters on the range break "in the active weekday direction"; take profit 25%-30% of ORB (by weekday);
breakeven: moves the stop after a 30%-65% trigger (by weekday). Initial stop NOT given. Claim: 95 trades, 72.6% win, PF 2.47, +$9,445; holdout 20 trades 85% PF 2.43.

## Our frozen version (middle of each range; gaps filled by declared assumptions)
- Exness USTEC CFD, NY clock with US DST. Range = high / low of the M1 bars 03:00-03:09 NY (skip if fewer than 8 bars).
- At 03:10 NY: buy stop at the range high, sell stop at the range low; first fill cancels the other; one trade a day.
- ASSUMED initial stop = the opposite side of the range (1.0 x range from the entry). Target = 0.275 x range from the entry.
- ASSUMED breakeven: the card's 30-65% trigger is larger than its 25-30% target, so it is read as 47.5% of the way to the target; then the stop moves to the entry.
- ASSUMED direction = both sides (the card's "active weekday direction" is undefined). Unfilled orders deleted and open trades closed at 11:00 NY.
- 1% of balance to the stop, lots rounded down. 1R = initial stop risk. Native Model 4, 150 ms, $10,000, 2020-01-01 -> 2026-12-19. MAIN first; drop if bad.
