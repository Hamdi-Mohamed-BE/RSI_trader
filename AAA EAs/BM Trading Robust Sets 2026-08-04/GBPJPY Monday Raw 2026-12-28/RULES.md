# GBPJPY Monday raw test (frozen 2026-12-28, before the run)
Source: tradebydata_en reel Dhf5o9pBJIH (spoken rules via saveto.ai): "Every Monday at 4 in the morning New York time buy pound yen; close it at 4 in the afternoon; no stop loss and no take profit."
Claims (1 lot, after spread + commission): 2015 -> Nov 2026 > $34,000, profitable 8 of 12 years, 6 years in a row since 2021, > $10,000 since 2025.
Rules: GBPJPY.ftm2 (FTMO GBPJPY M1, read-only export, clock checked vs Exness: 4 weeks in 2020 fixed), Mondays only, buy 1 lot at 04:00 New York (US DST), close 16:00 New York,
no stop, no target. No entry if the first tick is 5+ minutes late. FTMO commission $5 / lot round trip (USDJPY measured $2.51 / side; GBPJPY ASSUMED the same), swap none (intraday).
EA = FX Time Of Day Reels Raw 2026-12-24 research EA (unchanged EX5), mode 0, clock 1. Native MT5 Model 1, $100k, 150 ms, ONE run 2020-01-01 -> 2026-12-29.
R = signed % price move entry -> exit net of spread and commission (1R = a 1% move). MAIN only (owner rule 2026-12-28).
