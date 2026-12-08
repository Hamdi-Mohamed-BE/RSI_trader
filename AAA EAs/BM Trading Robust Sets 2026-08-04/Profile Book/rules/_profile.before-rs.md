# How the profile works together
Best 1-Step · 14 EAs · one MT5 account (FTMO 1-Step challenge or funded)

## The idea
Fourteen small, mostly unrelated edges run on one account at the same small risk (0.5% of the balance per trade). No single EA passes a challenge quickly or safely on its own. Together they trade about 4 times a day on gold, the Nasdaq, USDJPY and the FTSE. Average daily correlation between EAs is close to zero, so one EA's bad day is usually not everyone's bad day.

## Markets and timing
- Asia / Tokyo: USDJPY Gotobi (00:55 UTC), Asia range measured for Asia Breakout.
- London: USDJPY London (08:00-16:00 London), Asia Breakout (08:00-13:59 UTC), UK100 Monday dip.
- New York open: Nasdaq 5M (09:35), Overnight Bias ORB, Selective ORB V3, ORB VP Volume Confirmed (gold), Morning Momentum, Nasdaq Efficiency Breakout (09:40-15:55 NY).
- All day / swing: EMA3 (H4), 3 Way Gold breakout (12-16 UTC), Gold Breakout QL A, XAU RSI VWAP.

## Install
- `Ready for FTMO.bat`: one file, challenge or funded, all FTMO rules on. It asks: Challenge or Funded; on Funded the risk (Enter = 0.5%); NEW or CONTINUE account (size, highest end-of-day balance, best day); then a typed confirmation.
- `Best 1-Step - FTMO 1-Step guard.bat`: the same guarded package with every question asked.
- `Best 1-Step - no guard.bat`: the same 14 EAs without the guard (RiskSupport sizing, always trades at least the broker minimum lot).
- Helpers added as extra charts: Calyx Weekend Flat (closes EA trades before weekends / long breaks / US holidays), Calyx News Guard (blocks entries and closes EA trades around high-impact news, funded only), Calyx No Opposite (optional, OFF in Ready for FTMO).
