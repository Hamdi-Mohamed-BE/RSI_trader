# Aggressive EAs on BTCUSD - raw screen (2026-12-25)

Owner: "re run the aggressive EAs on btcusd and see if we can find an edge that works good on btc".
The 12 Aggressive Top EAs, exact package EX5 + inputs (`_00 Live profiles/Packages/Aggressive`), UNCHANGED (same clocks, same settings), on the broker's own
Exness BTCUSD, native MT5 Model 1, $100k, 0.5% of balance, 2020-01-01 -> 2026-12-24. R = net P&L / initial-stop risk. Windows: dev 2020 -> 2023-12-24,
validation -> 2024-12-24, OOS -> 2026-12-24 (previously unseen on BTC, but the EAs were picked on other assets over the same years).
Raw screen = PF >= 1.15 all, dev R > 0, val R > 0, still positive without the 5 best days. `run.py`, `analyze.py` -> RESULTS.json, `chart.py` -> BALANCE.png.
(A 24 h custom copy BTCUSD.exm1 was tried first; the import script never started, so the broker symbol was used.)

| EA | Trades | /month | /day | R | PF | Win | DD (R) | dev / val / OOS R | w/o best 5 days | Screen |
|---|---|---|---|---|---|---|---|---|---|---|
| Nasdaq Efficiency Breakout | 968 | 11.5 | 0.53 | +179.6 | 1.28 | 32.4% | 51.3 | +136.7 / +29.3 / +13.5 | +72.5 | PASS |
| Noise Band | 432 | 5.1 | 0.24 | +60.2 | 1.41 | 50.2% | 8.6 | +29.0 / +14.5 / +16.6 | +50.2 | PASS |
| Overnight Bias ORB | 777 | 9.3 | 0.43 | +56.5 | 1.20 | 44.4% | 17.6 | +21.4 / +14.2 / +20.8 | +41.5 | PASS |
| Gold Breakout QL (Together) | 1,220 | 14.5 | 0.67 | +48.8 | 1.24 | 39.2% | 9.0 | +22.5 / +10.8 / +15.5 | +34.9 | PASS |
| USDJPY London | 614 | 7.3 | 0.34 | +21.2 | 1.10 | 39.7% | 15.1 | -3.7 / +13.0 / +11.9 | +1.0 | fail |
| USDJPY Breakout Daily | 2,158 | 25.7 | 1.18 | +26.2 | 1.03 | 42.4% | 48.9 | -8.7 / +2.6 / +32.2 | -13.8 | fail |
| NQ Box B2 | 275 | 3.3 | 0.15 | +5.3 | 1.03 | 25.1% | 32.8 | -2.4 / -4.2 / +11.8 | -24.7 | fail |
| NQ Box A1 | 886 | 10.5 | 0.49 | +1.8 | 1.00 | 18.5% | 55.9 | -37.3 / +11.0 / +28.1 | -28.2 | fail |
| Nasdaq 5M | 1,481 | 17.6 | 0.81 | -28.1 | 0.95 | 44.0% | 68.6 | -55.1 / +13.0 / +14.0 | -73.3 | fail |
| USDJPY Breakout NYC | 2,436 | 29.0 | 1.33 | -32.2 | 0.97 | 40.4% | 115.8 | -51.8 / -25.0 / +44.6 | -75.8 | fail |
| Morning Momentum | 98 | 1.2 | 0.05 | +129.4 | 2.49 | 15.3% | 28.6 | +5.7 / +44.3 / +79.4 | -12.0 | INVALID |
| USDJPY Gotobi | 24 | | | (broken) | 0 | | | | | INVALID |

Notes
- Morning Momentum: fixed 75-price-unit stop = $75 on BTC (0.1-0.2% of price) -> huge lots; profit = a handful of days (negative without the best 5). Not a BTC result.
- Gotobi: 12-pip stop + yen-fixing calendar, meaningless on BTC (24 trades, all losers, 2,850 rejected orders).
- Gold Breakout QL: 13,650 rejected requests, all on 2020-03-13 (crash: sell-stop target below zero, [Invalid stops]); missed trades only.
- Trades per weekday: the New York / London clock EAs trade Mon-Fri by their own rules; GBQL and the USDJPY breakouts also trade Sat/Sun, so the tester did not block weekends.
- Nasdaq Efficiency Breakout made almost all of its R in 2022-mid 2023; flat since (OOS PF 1.08, DD 51R). Noise Band, ONB and GBQL rise steadily in every window.
- Not run yet: random-entry control, Monte Carlo, 2x cost, Dukascopy cross-check, FTMO / profile sims. BTC spreads are wide at Exness and swaps large (holding EAs).
