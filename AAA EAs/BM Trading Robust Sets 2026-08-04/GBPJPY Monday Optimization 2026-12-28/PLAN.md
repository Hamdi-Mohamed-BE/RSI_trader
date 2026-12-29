# GBPJPY Monday - optimisation (frozen 2026-12-28 before any search run)

Owner 2026-12-28: "do optimization and full pipeline on both; gbpjpy is not using stop loss, find the best stop loss approach; try different settings, dynamic trailing,
fixed TP and SL etc, different open and close timings". Raw (`GBPJPY Monday Raw 2026-12-28/`): Monday buy 04:00 -> 16:00 New York, 1 lot, no stop: 361 trades +23.9R PF 1.58.
Data: GBPJPY.ftm2 (FTMO M1, read-only export, clock checked), 1 lot, commission $5 / lot RT = 0.004R per trade (declared constant), no swap (all exits before 17:00 NY rollover).
R = % price move net of spread (1R = 1% move), as in the raw test. Engine = M1 bid bars + bar spread (ask = bid + spread); within a bar the stop is assumed hit before the target
(conservative); stop fill = min(bar open, stop) if gapped. Parity gate: engine RAW vs native raw within 2% trades and 5% R.

Split (data_split, end 2026-12-29): dev 2020-01-01 -> 2023-12-29, validation -> 2024-12-29, OOS -> 2026-12-29.

## Search space
- DAYS: Monday only / Monday-Friday
- ENTRY (New York): 00:00 / 02:00 / 03:00 / 04:00 / 05:00 / 06:00 / 08:00
- EXIT (New York): 10:00 / 12:00 / 14:00 / 16:00 / 16:55
- SL: none / 0.25% / 0.5% / 1.0% of entry price / 1 x ATR / 2 x ATR (ATR = mean daily high-low of the 14 previous New York days)
- TP (only with a SL): none / 1R / 2R / 3R (R = stop distance)
- TRAIL: none / 0.5 x ATR / 1 x ATR behind the highest bid since entry, active at once
- BE: no / yes (stop to entry at +1 stop distance; only with a SL)
Without SL: TP none, BE no (trailing allowed).

## Selection (dev only), then the gates
1. Eligible: dev trades >= 100 (Monday only ~200 in dev). Rank by dev R / closed DD.
2. Plateau: >= 70% of one-step neighbours have dev R > 0; first 3 qualifying = finalists.
3. Validation: val R > 0 and val R/DD >= raw val R/DD; best on val R/DD = PICK, else NO_IMPROVEMENT (keep raw).
4. Walk-forward (robustness.walk_forward, 3 y train / 1 y test, pre-OOS, 2,000 blind runs): p <= 0.10.
5. OOS once (raw and PICK). On the PICK: Monte Carlo three-way, cost stress 2x, random-entry control (200 copies, robustness.random_entry_control), native MT5 confirmation.
