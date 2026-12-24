# FX fixing flows around the London 4 p.m. fix (Krohn, Mueller & Whelan 2024): raw test (frozen 2026-12-21, before any run)

Owner 2026-12-21: forex ideas one by one (#1 after the month-end idea was dropped). Source: Krohn, I., Mueller, P. & Whelan, P. (2024), "Foreign exchange fixings
and returns around the clock", Journal of Finance 79(1). Claim: the US dollar appreciates in the hours before the major fixes and depreciates after them (a V shape
around the Tokyo 9:55 JST and London 4 p.m. fixes). Tokyo part not re-tested here: our USDJPY Gotobi study (2026-12-08) found the after-Tokyo-fix USD drop
only on gotobi days (+2.6 pips) and ~+0.3 pip on other weekdays. Rules below are ours, frozen before any run.

## Rules (MAIN = PRE + POST)
- Every weekday (London date). PRE: buy USD at market at the first tick at or after 14:00 London, exit at the first tick at or after 16:00 London.
  POST: sell USD at the first tick at or after 16:02 London (after the 15:58-16:02 fix window), exit at 18:00 London.
- EURUSD / GBPUSD / AUDUSD: buy USD = sell the pair; USDJPY: buy USD = buy the pair.
- Stop = 3 x ATR(14) of the closed H1 bars; no target. Risk 1% of balance to the stop, lots rounded UP. One position at a time per pair.
- Pairs: EURUSD, GBPUSD, USDJPY, AUDUSD (each run separately, $10,000).

## Assumptions (frozen)
- Exness tester, server = UTC, London DST as the month-end study. Native Model 1 (M1 OHLC) screen, 150 ms, 2020-01-01 -> 2026-12-19; Model 4 confirmation only
  if a main pair passes. R = net / 1% of the balance at entry. Tester spreads before 2026 are known to be too small (Gold Channel Breakout spread check
  2026-12-21) -> a cost stress with real spreads is required before any pass. EA: `EA/FX Fix Flow Research EA.mq5`.
- Owner rule 2026-12-21: MAIN first; if it looks bad from the start, drop the idea without controls.

## Runs (MAIN first)
- MAIN_<pair> (PRE + POST), then (only if MAIN is promising) PRE / POST alone, controls at other hours (10:00-12:00 / 12:02-14:00 London), random direction.

## Gate (raw)
As the month-end study: PF >= 1.15; development and validation > 0; positive without the best 5 days; beats the controls; random-entry p <= 0.10;
three-way MC; 2x costs > 0.

## Outcome (2026-12-21) - DROPPED (MAIN bad from the start)
Native Model 1 MAIN, 2020-01-01 -> 2026-12-19, $10k, 1%: EURUSD 3,615 trades (43/month) -97.5R PF 0.86 (-63.7%); GBPUSD -82.1R PF 0.88; USDJPY -78.2R PF 0.86;
AUDUSD -147.6R PF 0.77. Both legs negative on every pair; negative before commission / swap (spread included). Controls not run.
