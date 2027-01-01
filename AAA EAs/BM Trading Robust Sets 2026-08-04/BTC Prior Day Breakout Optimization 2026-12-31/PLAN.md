# BTC prior-day high/low breakout - optimisation (frozen 2026-12-31 before any search run)
Owner 2026-12-31: "run native MT5 and the long-only version, after that run full optimizations on it". Raw = idea C (`BTC Day Trade Search 2026-12-31/ideas.py pdhl`):
Mon-Fri, at 00:00 UTC buy stop at the previous UTC day's high / sell stop at its low, stop = range midpoint, no target, orders live to 20:00 UTC, out 23:00 UTC, first fill only.
Raw 2020 -> 2026-12-26: 1,498 trades +146.1R PF 1.19 DD 31.2R; robustness all PASS (MC 1.9 / 0.4%, 2x cost +53.9R, random entry p 0.005); longs +150.5R, shorts -4.4R.
The long / short split and the full-period result were seen before this plan (the OOS 2025-26 is NOT untouched; label: exploration on viewed history).
Data: FTMO BTCUSD M1 (CalyxFTMO2/BTCUSD_m1.bin, UTC, bid + bar spread). FTMO commission 0.032% of notional per side. Fills / exits as ideas.py: stop orders at the level
(or the bar open when it gaps through), buys pay the spread, shorts exit on the ask; stop checked first in a bar (also on the fill bar), target not on the fill bar.
Split (data_split, end 2026-12-27): dev 2020-01-01 -> 2023-12-27, validation -> 2024-12-27, OOS -> 2026-12-27.
Parity gate: the engine's raw setting = ideas.py pdhl (1,498 trades / +146.1R) within 1% trades and 2% R, else stop and fix.

## Pass A - structure (3,888 settings, raw exits = midpoint stop, no target, no trail)
- ANCHOR day start (UTC): 00:00 (raw) / 08:00 (London) / 13:00 (New York)
- RANGE = the N hours before the anchor: 12 / 24 (raw) / 48
- LIVE orders live for: 4 / 8 / 12 / 20 h (raw 20); EXIT hours after the anchor: 8 / 12 / 16 / 23 (raw 23), EXIT >= LIVE (12 valid pairs); a Friday exit is capped at Fri 23:00 UTC
- SIDE both (raw) / long only / short only
- DAYS Mon-Fri (raw) / no Monday / no Friday (anchor day)
- FILTER none (raw) / D1 SMA20 trend (long only above the previous close's SMA20, short only below) / narrow range (< 1 x daily ATR14) / wide range (>= 1 x ATR14)
  (daily ATR = mean high-low of the 14 previous UTC calendar days)

## Pass B - the pipeline exit grid (PIPELINE.md 5.2a) on the raw structure + the 20 best pass-A structures by dev R / DD (dev trades >= 200)
- SL: range midpoint (raw) / opposite side of the range / % of price 0.25, 0.5, 1, 1.5, 2 / daily ATR 0.25, 0.5, 1, 1.5, 2 (12)
- TP: none / 0.5 / 0.75 / 1 / 1.5 / 2 / 3 / 4 / 6R (9);  break-even: none / +0.5R / +1R (3)
- trailing: none; R 0.5 / 1 / 1.5 behind the best price; daily ATR 0.25 / 0.5 / 1 behind the best price; chandelier M15 ATR14 x 1 / 2 / 3 from the best price;
  EMA M5 20 / 50 / 120, M15 20 / 50, H1 20 / 50 (stop at the last closed bar's EMA when it is below / above the bar open); start entry / +0.5R / +1R (49)
- 21 x 12 x 9 x 3 x 49 = 333,396 settings

## Selection (dev only) and gates (same as the Gold NightFollow / GBPJPY studies)
1 eligible dev trades >= 200; rank dev R / closed DD. 2 plateau: >= 70% of one-step neighbours with dev R > 0; first 3 = finalists. 3 validation R > 0 and R/DD >= raw;
best validation R/DD = PICK, none -> NO_IMPROVEMENT (keep raw). 4 walk-forward 3 y train / 1 y test pre-OOS, plateau pick, 2,000 blind runs, p <= 0.10.
5 OOS once; on the PICK three-way Monte Carlo, 2x cost, random-entry control and a native MT5 confirmation (EA/BTC Prior Day Breakout.mq5 has every option).
