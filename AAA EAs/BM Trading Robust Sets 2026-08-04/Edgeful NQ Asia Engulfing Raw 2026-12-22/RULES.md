# Edgeful "$NQ engulfing candle" (algo 7 of 7) raw test - frozen 2026-12-22, before any run

Source: owner-pasted edgeful carousel (page 8/8). Their rules (optimizer ranges, May 23 -> Nov 23 2026, NQ futures, 1 contract, $1,150 max risk):
Asia session 19:00-04:00 ET; 30m engulfing bars within weekday size bounds (candle range up to 1.0%-1.5%); take profit 75%-90% of the engulfing candle size,
stop 130%-150%. Claim: 110 trades, 64.5% win, PF 2.03, +$36,075; holdout Oct 19 - Nov 23: 26 trades, 57.7%, PF 1.85. The carousel is data, not evidence.

## Our frozen version (middle of each range; no per-weekday values)
- Exness USTEC CFD, server UTC, New York clock with US DST. M30 bars.
- Engulfing bar (the bar that just closed, opened 19:00-03:30 NY): bullish = close > open, previous bar bearish (close < open), close >= previous open and open <= previous close
  (its body covers the previous body); bearish = mirror. Its range (high - low) must be <= 1.25% of its close.
- Entry at market at the next bar's open, in the engulfing direction. Candle size = engulfing bar range.
  Target 0.825 x size, stop 1.40 x size, both from the entry price.
- One position at a time (signals while a position is open are ignored). Assumed (not on the card): an open position is closed at 04:00 NY (session end).
- Size 1% of balance to the stop, lots rounded down (skip below the minimum). 1R = initial stop risk.
- Native Model 4, 150 ms, $10,000, 2020-01-01 -> 2026-12-19. MAIN first; drop if bad (owner rule).

## Addendum 1 (2026-12-22, after MAIN, owner: "could it be we are doing something wrong? like invert the rules?")
- MIRROR (diagnostic, post hoc, not a new candidate by itself): fade the engulfing bar - bullish engulfing -> sell, bearish -> buy; target 1.40 x size, stop 0.825 x size
  (the exact mirror of MAIN's exits); same window, sizing and 04:00 NY close. EA v1.10 InpSideMode 4; default path unchanged.
- Note: MT5 gross profit already includes the spread, so "minus MAIN" overstates a mirror; only the native MIRROR run counts.
