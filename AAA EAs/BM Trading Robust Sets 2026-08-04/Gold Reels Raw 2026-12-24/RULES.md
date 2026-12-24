# Gold reels (tradebydata_en): raw rules (frozen 2026-12-24, before any run)
Spoken transcripts via saveto.ai. Author claims are claims, not evidence. XAUUSD.exm1 (Exness M1 bars, 24 h custom symbol), native MT5 Model 1, $100k,
2020-01-01 -> 2026-12-19. Stop rules: fixed $1,000 risk per trade (1R = $1,000, no compounding; the videos used 0.1 lot / $100). No-stop rules (2, 9): 1 lot, R = signed % price move (1R = 1% move).
Times at the first tick at / after the minute (no action if 5+ minutes late). Weekdays only, except rule 13 (tracks every tick).

| Mode | Reel | Rule |
|---|---|---|
| 1 | 1 | 08:00-09:00 London box: at 09:00 buy stop high / sell stop low, OCO, stop = other side, no target. 14:30 London: if no position open (never filled or already stopped), cancel and repeat with the 13:30-14:30 box. Close all 16:55 London. |
| 2 | 2 | M30 SMA10 / SMA50 (close) cross on the closed bar: up = close short + buy, down = close long + sell. Always in, no stop / target, held overnight (swap counted). |
| 6 | 6 | 09:30-10:00 NY candle: green -> buy at 10:00, red -> sell; stop at the candle's other end, target 10 x stop distance. Close 16:00 NY. |
| 7 | 7 | 09:30-11:00 NY (three M30 candles) high / low: at 11:00 OCO buy stop / sell stop, stop opposite side, target 1R (box height). Close 16:00 NY. |
| 8 | 8 | Bid at 08:20 NY: buy stop +0.1%, sell stop -0.1%, OCO, stop = the other level (0.2%). Close 13:30 NY. |
| 9 | 9 | 09:30-09:35 NY M5 candle opens above the prior trading day's 16:00 NY bid and closes green -> buy at 09:35, close 16:00 NY. Long only, no stop. |
| 11 | 11 | 09:30-09:45 NY candle: buy stop high, sell stop low (both may fill, each once a day), stop = min(0.3% of entry, candle range), target 1%. Close 15:45 NY. |
| 13 | 13 | H4 candles aligned to 22:00 NY (22/02/06/10/14/18 NY). At each close with no position: cancel and place buy stop high + $0.10, sell stop low - $0.10, OCO, stop = the other line, no target. Close 16:55 NY (author's added close). The Sunday 18:00 boundary uses the Friday 14:00-17:00 data (assumption). |
Controls for survivors: random side (2, 6, 9), shifted times (+-60 min) for the breakout boxes, MC, 2x cost.
