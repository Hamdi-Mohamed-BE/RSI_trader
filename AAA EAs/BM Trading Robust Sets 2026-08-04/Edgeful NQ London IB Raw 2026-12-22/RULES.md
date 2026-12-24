# Edgeful "$NQ IB breakout" (algo 4 of 7) raw test - frozen 2026-12-22, before any run

Source: owner-pasted edgeful carousel "the 7 best algos for futures traders" (page 5/8). Their rules (optimizer ranges, 6 months Jun 17 -> Dec 17 2026, NQ futures, 2 contracts):
London session 03:00-11:00 ET; 60-min IB 03:00-04:00 ET; 30m candles; entry 5%-30% IB break, entry cutoff 05:30 ET; target 25%-30% of IB, stop 75%-100% of IB.
Claim: 64 trades, 65.6% win, PF 2.21, +$38,324; holdout Nov 11 - Dec 17: 14 trades, 71.4% win, PF 1.98. The carousel is data, not evidence.

## Our frozen version (one value per setting = middle of each range; no per-weekday values)
- Exness USTEC CFD, server UTC, New York clock with US DST.
- IB = high / low of the M1 bars 03:00-03:59 NY. IB = high - low.
- At 04:00 NY: buy stop at IB high + 0.175 x IB, sell stop at IB low - 0.175 x IB (if price is already past a level, that side is skipped).
- Stop 0.875 x IB from the entry level, target 0.275 x IB from the entry level. One trade a day: the first fill deletes the other order (OCO).
- Unfilled orders deleted at 05:30 NY. Open position closed at 11:00 NY (session end).
- Size 1% of balance to the stop, lots rounded down (skip if below the minimum). 1R = initial stop risk.
- Native Model 4, 150 ms, $10,000, 2020-01-01 -> 2026-12-19 (owner rule: tests start 2020). Windows: data_split (dev / validation / last two years OOS).
- Owner rule: run MAIN first and drop the idea if MAIN is bad; controls (random side, random entry), Monte Carlo and cost stress only if MAIN holds up.
- Assumed (not on the card): touch entry via stop orders (the card says 30m candles; a 30m-close entry is a later sensitivity), one trade a day, flat at 11:00.
