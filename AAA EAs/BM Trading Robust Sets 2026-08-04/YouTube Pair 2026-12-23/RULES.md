# YouTube Pair raw rules (frozen 2026-12-23 before any run)
Sources (descriptions only; audio download refused by YouTube 403): 2FrfwnzsNBk "XAUUSD 15-Minute ORB Backtest: 2,147 Trades" (Alpha Unpacked) and Fo2Py_v-vt4
"An 84-Year-Old's Day Trading Rule Just Humiliated Me" (Algovibes, 2026-12-23). Owner rule: tests start 2020-01-01; end 2026-12-19. MT5 native, Model 1 (M1 OHLC) on 24 h custom
copies (XAUUSD.dkm1 / USTEC.dkm1 = Dukascopy M1 bars, Exness specs, no commission; the Exness symbols are unusable this week: Christmas session table applied to all history).
Commission added afterwards in R (USTEC $0.625 per lot; XAUUSD $5.50 per 100 oz round trip).
## GORB - gold 15-minute ORB (video 1)
Range 09:30-09:45 NY (M1 bars 09:30-09:44). At 09:45 buy stop at the range high, sell stop at the range low, each side once a day (no OCO: both can fill). SL = the CLOSER of 0.3% of
price and the opposite range side; TP 1% of price. Pendings deleted 15:30 NY, positions closed 15:45 NY. 1R = $100 to the stop (video: fixed 0.1 lot -> claim check GORB_LOT01
2021-07-01 -> 2026-11-21 at 0.1 lot: video +$9,666 before costs / +$5,354 after, 2,147 trades, PF 1.11 / 1.06, win 36%).
## LW - Larry Williams volatility breakout, USTEC (video 2)
Open = open of the 09:30 NY M1 bar; prior range = high - low of the prior trading day's 09:30-16:00 NY session; buy stop at open + 0.5 x range, sell stop at open - 0.5 x range;
first fill cancels the other; no stop; exit 15:59 NY (the close). ASSUMED: RTH open / RTH range (the video trades futures, which open 18:00), one trade a day, no reversal.
Sensitivity LW_REV: the other order stays and reverses the position. Size 1x notional ($10k on $10k), 1R = 1% of notional. Video: 2010-2026 NQ futures, 3,069 trades, +5 pts / trade
after costs, 2010-2017 flat, half the profit from 10 days; S&P / Dow / Russell ~ zero.
Both: NYSE holidays skipped; early-close days flat 12:59 NY.
