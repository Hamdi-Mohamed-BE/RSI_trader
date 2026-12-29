# Gold NightFollow raw test (frozen 2026-12-28, before the run)
Source: tradebydata_en reel DhgOKBQBbFh ("NightFollow Gold", from Nurali Sulaimanov's guide, Nov 2026), spoken rules via saveto.ai:
1 at 16:00 New York note the gold price; 2 at 08:00 New York next morning compare: higher -> buy, lower -> sell; 3 stop loss 1% of the price, no take profit; 4 close at 16:00 New York.
Claims (0.1 lot after spread): 2015 -> now ~$34k, 9 of 12 years profitable, > $22k since 2025.
Assumptions: every weekday; reference = bid at the last 16:00 NY (Friday for Monday); equal -> no trade; first tick within 5 minutes of the time, else skip; prices = bid (sell) / ask (buy).
Data: XAUUSD.ftm2 (FTMO prices, UTC clock) 2020-01-01 -> latest; 2021 replaced by XAUUSD.d21 (Dukascopy) because FTMO 2021 gold has bad spikes (GOLD2021_CHECK.json).
Native MT5 Model 1, $100k, 150 ms, 0.1 lot. FTMO commission $6 / lot round trip. R = net / loss at the 1% stop (1R = 1% move). MAIN only (owner rule).
