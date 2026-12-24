# FX time-of-day reels: raw rules (frozen 2026-12-24, before any run)
Source: tradebydata_en reels, spoken transcripts via saveto.ai (owner request). The author's own results are claims, not evidence.
Data: Exness M1 bars as 24 h custom symbols `<PAIR>.exm1` (ImportBrokerFX.mq5; the tester applies the current Christmas session table to all history this week). Native MT5 Model 1, $100k, 1 lot per trade (as in the videos), 2020-01-01 -> 2026-12-19, spread from the bars, no commission (Exness standard), swap from the symbol spec.
No stop and no target in any rule (as stated). R per trade = signed % price move entry -> exit (1R = a 1% move), net of spread.

| Variant | Reel | Symbol | Clock | Days | Entry | Exit | Side |
|---|---|---|---|---|---|---|---|
| R10 | 10 | EURUSD | UTC, no DST shift | Mon-Fri | 08:00 | 12:00 | sell |
| R4 | 4 | EURUSD | New York | Wed-Fri | 05:00 | 08:00 | sell |
| R5 | 5 | EURJPY (+ R5G on GBPJPY, the article pair) | UTC | Mon | 08:00 | 20:00 | buy |
| R12 | 12 | GBPJPY | New York | Mon-Fri | 10:00 | 16:00 | buy |
| R14 | 14 | USDJPY | New York | Mon-Fri | 11:00 | 16:55 | buy |
| R3 | 3 | GBPUSD | London | last trading day of the month (weekends only, no holiday calendar) | 16:02 | 16:07 | against the 15-min candle closing 16:00 London (green -> sell, red -> buy, doji -> no trade) |

Entry at the first tick at / after the entry minute; no entry if that tick is 5+ minutes late. Exit at the first tick at / after the exit minute.
Controls (only if MAIN looks good): random side per day (seeds 1, 2), the same window on the other weekdays where relevant, random-entry p, MC resample / randomize, 2x spread, buy & hold.
