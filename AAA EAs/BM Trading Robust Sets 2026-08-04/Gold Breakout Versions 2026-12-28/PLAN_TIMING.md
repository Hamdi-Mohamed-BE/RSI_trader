# Gold Breakout timing settings (owner 2026-12-28: "keep current version as it, just try different timing settings")

Frozen BEFORE any timing run. Version = installed Gold Breakout (v1.30 Together, package EX5, inputs as installed). Only timing inputs change.
Data / method = gbv.py: native Model 1, FTMO gold XAUUSD.ftm2 2020-01-01 -> 2026-12-19 + Dukascopy gold 2021 (XAUUSD.d21), $100k, 0.5%, then stats.py lanes
(FTMO $6/lot RT, weekend / holiday flat, R from the initial stop).

Step 1, one change at a time vs installed (TOG = first 01:00, last 20:00 UTC, max 3/day, flat 20:45 UTC):
- first entry hour 0 / 3 / 6 / 8 UTC  (F0 F3 F6 F8)
- last entry hour 12 / 16 / 18 UTC    (L12 L16 L18)
- max entries per day 1 / 2 / unlimited (M1 M2 M0)
- daily flat 16:45 (orders until 16:00) / 18:45 (orders until 18:00) UTC (X16 X18)

Rule: a change PASSES if, versus installed, BOTH dev (2020-01-01 -> 2023-11-28) R and R/DD are higher, AND validation (2023-11-28 -> 2024-11-28) R and R/DD are not lower.
Step 2: if two or more changes pass, combine all passing changes (one per dimension, best dev R/DD) and run once; same rule.
Out of sample (2024-11-28 -> 2026-12-14) is shown after the decision only. Profile sims (FTMO 1-Step, guard ON) only for a passing setting.
No change passes -> keep the installed timing.
