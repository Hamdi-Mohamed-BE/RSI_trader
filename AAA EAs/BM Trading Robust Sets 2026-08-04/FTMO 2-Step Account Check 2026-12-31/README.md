# FTMO 2-Step account check (2026-12-31)

`check.py` (read-only) -> `CHECK.json`. Account: $25k FTMO Challenge 2-Step, FTMO-Server4, 1:100, hedging. Best Plus 16 already running on it.

- Prices: the ticks from 2026-12-15 to 12-24 match the 1-Step tick export: the same bid in 99.4-100% of overlapping seconds, and p99 difference 0.
- Spreads match the 1-Step account at every UTC hour:
  - US100: 1.45 pts during 14-20 UTC.
  - Gold: $0.47.
  - USDJPY: 0.3 pip (0.9 pip at 22 UTC).
  - BTC: $1.00.
- Specs / swaps are equal. Small changes since the 2026-12-27 export: USDJPY swap long +1.98 (was +0.34), US100 -706 / +27.
- Commission:
  - USDJPY $2.50 / lot / side, same as the streams.
  - Gold about $2.0-2.5 / lot / side (0.01-lot cents rounding). The streams use $3, which is conservative.
  - US100: 0.
  - **BTCUSD: 0.032% of notional per side.** The streams used the Exness rate (ASSUMED): about 0.003R / trade instead of about 0.027R.
    That is about +18.5R too optimistic over 750 trades 2022-26; the BTC lane drops from +28.6R to about +10R.
- Two positions were closed from the desktop terminal at 11:16 UTC on 12-31 (reason CLIENT, magic 0): USDJPY Breakout NYC +$34.59 and NightFollow -$17.63.
