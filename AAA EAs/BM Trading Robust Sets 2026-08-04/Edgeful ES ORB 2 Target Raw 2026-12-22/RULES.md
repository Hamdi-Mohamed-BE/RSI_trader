# Edgeful "$ES ORB 2-target" (algo 2 of 7) raw test - frozen 2026-12-22, before any run

Source: owner-pasted edgeful carousel (page 3/8). Their rules (optimizer ranges, Jun 17 -> Dec 17 2026, ES futures, 2 contracts, $1,350 max risk):
NY 09:30-16:00 ET; 30-min ORB 09:30-10:00; 15m candles; enters 2 contracts on the range break; TP1 35%-45% of ORB (first contract), TP2 50%-55% (second);
stop 80%-110% of ORB (by weekday). Claim: 79 trades, 68.4% win, PF 2.21, +$36,884; holdout 11 trades, 72.7%, PF 3.25.

## Our frozen version (middle of each range)
- Exness US500 CFD, NY clock with US DST. Range = high / low of the M1 bars 09:30-09:59 NY (skip if fewer than 24 bars).
- At 10:00 NY: two buy stops at the range high and two sell stops at the range low, each half of the size. The first side filled deletes the other side.
- Stop 0.95 x range from the entry for both halves; half 1 target 0.40 x range, half 2 target 0.525 x range. One setup a day.
- No entry cutoff on the card: unfilled orders deleted and open halves closed at 15:55 NY (CFD quotes end 16:00).
- 1% of balance to the stop for the whole setup (two halves rounded down). 1R = the whole setup's initial risk; results counted per setup (both halves together).
- Native Model 4, 150 ms, $10,000, 2020-01-01 -> 2026-12-19. MAIN first; drop if bad. Assumed: touch entry via stop orders (card: 15m candles).
