# GBPJPY Monday - optimisation result (2026-12-28): NO_IMPROVEMENT_AT_VALIDATION, keep raw
PLAN.md frozen before the search. Engine parity vs native raw exact (361 / 361 trades, +23.83R). 8,610 settings (Monday / all days, entry 00-08 NY, exit 10:00-16:55 NY, stop none /
0.25 / 0.5 / 1% of price / 1-2 ATR, target 1-3R, trailing 0.5 / 1 ATR, break-even). FTMO has no GBPJPY bars 16:55-17:00 NY after 2020 -> the 16:55 exit has trades only in 2020 (data gap).
Raw dev +12.3R PF 1.45 DD 4.6R, val +5.8R PF 2.42 R/DD 4.31. Finalists (all 00:00 NY entry, 0.5-1% stop, 2-3R target, 0.5 ATR trail): dev +20.6 to +21.5R PF 1.80-1.83, val +2.1R
R/DD 1.11-1.29 -> FAIL. Walk-forward FAIL (p 0.20). Stop diagnostic (STOP_DIAG.json, raw timing): none +23.8R PF 1.58; 1% + BE +21.2R; 1% +20.2R; 0.5% +18.0R; 0.25% +13.6R;
2 ATR never triggers. Best protective stop if one is needed: 1% of price (+ break-even at +1%).
