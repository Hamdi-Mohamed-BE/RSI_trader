# Nasdaq Two Down Days - optimisation (frozen 2026-12-28 before any search run)

Owner 2026-12-28: "then try optimize this one" (after the raw test `Nasdaq Two Down Days Raw 2026-12-28/`, RAW MAIN 2020-01-02 -> 2026-12-24: 203 trades +66.8R PF 1.38).
Pipeline stage 5 (PIPELINE.md): full search, dev / validation / OOS split, plateau pick, walk-forward, Monte Carlo on the pick; native MT5 confirmation of the pick.

Data: US100.h20 stitched M1 (Dukascopy to 2021-09-20 shifted to FTMO level, FTMO after), FTMO swap $7.1021 per lot per calendar night (calibrated on the raw native run), no commission.
Engine (engine.py): decisions at 15:55 New York (price = open of the 15:55 M1 bar = bid; ask = bid + bar spread), $100k fixed notional, R = 1% move on $100k (same as raw).
Parity gate: engine MAIN vs native raw MAIN within 2% trades and 5% R, else stop and fix.

Split (data_split, end 2026-12-24): dev 2020-01-02 -> 2023-12-24, validation -> 2024-12-24, OOS -> 2026-12-24.

## Search space (3,888 configs)
- N down days: 1 / 2 / 3
- down day definition: C2C (decision price < previous decision price) / RED (decision price < the 09:30 NY open that day)
- min total drop over the N days (previous decision before the streak -> today): 0 / 1% / 2%
- hold H trading days: 1 / 2 / 3 / 4 / 5 / 7
- early exit at the first up close (decision price > previous decision price): no / yes (max H)
- trend filter: none / decision price > SMA200 of decision prices / > SMA50
- protective stop: none / 3 x ATR / 5 x ATR (ATR = mean |decision-to-decision change| of the last 14 days), checked on M1 bid lows, fill at the stop or the bar open if gapped through
- weekend: hold (raw) / flat (exit at the last decision of the week; no entry on that day) = FTMO funded compatible

## Selection (dev only)
1. Eligible: dev trades >= 60. Rank by dev R / closed DD.
2. Plateau: walk the ranking; a config qualifies if >= 70% of its one-step neighbours (change one dimension by one step) have dev R > 0. First 3 qualifying = finalists.
3. Validation: finalist must have val R > 0 and val R/DD >= raw MAIN val R/DD. Best finalist on val R/DD = PICK; none -> NO_IMPROVEMENT, keep raw.
4. Walk-forward (robustness.walk_forward, 3 y train / 1 y test, pre-OOS only, plateau pick per fold, 2,000 blind runs): p <= 0.10 required.
5. OOS once for raw and PICK (shown after the decision). Monte Carlo three-way on PICK (all period); native MT5 confirmation of PICK.

## Addendum 1 (2026-12-28, before any search result was looked at)
Owner, same day: "do optimization and full pipeline on both ... try different settings, dynamic trailing, fixed TP and SL etc, different open and close timings".
The first search (3,564 configs, engine.v1.py, SEARCH.json) finished but was NOT opened; it is superseded (kept as SEARCH.v1.json). Added dimensions:
- DEC decision / entry / exit time (New York): 15:00 / 15:30 / 15:55 (raw)
- TP fixed target: none / 2 x ATR / 4 x ATR above entry (checked on M1 bid highs; stop wins a bar that touches both)
- TRAIL dynamic trailing stop: none / 2 x ATR / 3 x ATR behind the highest bid since entry (on top of the protective stop if any)
Total 96,228 configs. Neighbour = one step in one dimension. Selection, gates and parity unchanged (parity re-checked on RAW).
