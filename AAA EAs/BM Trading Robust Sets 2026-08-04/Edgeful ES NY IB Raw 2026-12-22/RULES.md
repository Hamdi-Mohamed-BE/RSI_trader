# Edgeful "$ES IB high-reward" (algo 6 of 7) raw test - frozen 2026-12-22, before any run

Source: owner-pasted edgeful carousel (page 7/8). Their rules (optimizer ranges, Jun 17 -> Dec 17 2026, ES futures, 2 contracts):
NY session 09:30-16:00 ET; 30-min IB 09:30-10:00; 5m candles; entry 5%-40% IB break, entry cutoff 12:00 ET; target 80%-95% of IB, stop 45%-50% of IB.
Claim: 62 trades, 41.9% win, PF 2.59, +$44,727; holdout Nov 11 - Dec 17: 11 trades, 45.5%, PF 2.64. The carousel is data, not evidence.

## Our frozen version (middle of each range)
- Exness US500 CFD, server UTC, NY clock with US DST. IB = high / low of the M1 bars 09:30-09:59 NY (skip the day if fewer than 24 of 30 bars).
- At 10:00 NY: buy stop at IB high + 0.225 x IB, sell stop at IB low - 0.225 x IB (side skipped if price is already past it). OCO, one trade a day.
- Stop 0.475 x IB and target 0.875 x IB from the entry level. Unfilled orders deleted at 12:00 NY; open position closed at 15:55 NY (CFD quotes end 16:00).
- 1% of balance to the stop, lots rounded down. 1R = initial stop risk. Native Model 4, 150 ms, $10,000, 2020-01-01 -> 2026-12-19. MAIN first; drop if bad.
- EA = the London IB EA with NY defaults (`EA/Edgeful ES NY IB Research EA.mq5`); copied into the tester under its own name (CalyxEdgefulESIB).
