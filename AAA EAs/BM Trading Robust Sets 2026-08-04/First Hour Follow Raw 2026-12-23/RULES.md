# E18 items (Algovibes / pythonforfinance) - frozen 2026-12-23 before any run

Sources (transcripts here, data not authority):
- rSLZ401ijMM S&P overnight vs intraday (SPY 1995-2025): almost all gains overnight before 2015, much weaker after; his conclusion "probably not
  really a tradeable edge". NOT re-tested: our CFD version (Nasdaq Overnight, PF 0.95) already failed and CFD overnight swap removes the drift.
- jFa6u-7E10U first hour vs rest of day (Bitcoin 1h, 300 days): correlation 0.018, p 0.745, "no meaningful strategy"; asks viewers to test stocks.

## Test (Python replay, read-only Exness M1 bid bars; NY clock with US DST; 2020-01-01 -> data end)
- Indices USTEC / US500 / US30: first hour = 09:30-10:30 NY cash session. Signal = sign(close 10:29 - open 09:30). FOLLOW: trade that direction
  from the 10:30 bar open to the 15:55 bar open. Also correlation of first-hour return vs rest-of-day return.
- 1x notional, 1R = 1% of price (no stop). Cost per trade = max(bar spread, floor) once (index floor 1.5 USTEC / 0.5 US500 / 2.0 US30 points;
  2025-26 bars record 0 spread). Days with a cash session < 380 bars skipped (half days).
- FADE = the opposite side (same trades negated before cost). MAIN = FOLLOW on USTEC; drop if bad.
