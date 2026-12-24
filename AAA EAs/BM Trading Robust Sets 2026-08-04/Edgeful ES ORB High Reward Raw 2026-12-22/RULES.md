# Edgeful "$ES ORB high-reward" (algo 5 of 7) raw test - frozen 2026-12-22, before any run

Source: owner-pasted edgeful carousel (page 6/8): ES, NY 09:30-16:00 ET, 25-min ORB, 5m candles, 1 contract, $3,000 max risk, long and short breakouts,
stop 25% of ORB, target 40%-50% of ORB (by weekday). Claim: 103 trades, 50.5% win, PF 2.34, +$23,457; holdout 17 trades, 47.1%, PF 2.30.

## Our frozen version (middle of each range)
- Exness US500 CFD, NY clock with US DST. Range = high / low of the M1 bars 09:30-09:54 NY (skip if fewer than 20 bars).
- At 09:55 NY: buy stop at the range high, sell stop at the range low; first fill cancels the other; one trade a day.
- Stop 0.25 x range and target 0.45 x range from the entry. No entry cutoff on the card: orders deleted and the trade closed at 15:55 NY.
- 1% of balance to the stop, lots rounded down; 1R = initial stop risk. Native Model 4, 150 ms, $10,000, 2020-01-01 -> 2026-12-19. MAIN first; drop if bad.
- Assumed: touch entry via stop orders (card: 5m candles).
