# How the profile works together
Best 1-Step · 18 EAs in the challenge, 19 once funded · one MT5 account (FTMO 1-Step challenge or funded)

## The idea
Many small, mostly unrelated edges run on one account at the same small risk (0.5% of the balance per trade). No single EA passes a challenge quickly or safely on its own. Together they trade about 4 times a day on gold, the Nasdaq, USDJPY and the FTSE. The average daily correlation between EAs is 0.03, so one EA's bad day is usually not everyone's bad day. Relative Strength is switched on only after the account is funded.

## Markets and timing
- Asia / Tokyo: USDJPY Gotobi (00:55 UTC).
- London: USDJPY London (08:00-16:00 London), UK100 Monday dip (Mondays, London session).
- New York open: Nasdaq 5M (09:35), Overnight Bias ORB, ORB Volume Profile and ORB VP Volume Confirmed (gold), US100 ORB New York M30, Morning Momentum, Nasdaq Efficiency Breakout (09:40-15:55 NY), Month-End Flow (10:30 NY, first 3 days of the month), Relative Strength (10:00 NY, funded only), DMC Fresh Reaction US100.
- Fed days: FOMC Gold Presser (14:50 New York on press-conference days, about 8 a year).
- All day / swing: EMA3 (H4), 3 Way Gold breakout (12-16 UTC) and momentum (H4), Gold Breakout QL, XAU RSI VWAP, XAU Squeeze Momentum (H1).

## Two ways the profile runs
- **Guarded (prop accounts):** every EA is built with the FTMO 1-Step guard described on the next page. Challenge or funded is chosen at install; the funded install asks the risk (default 0.5%).
- **No guard (own / broker accounts):** the same EAs without the prop guard. Every EA risks **0.5% of the current balance** per trade (Nasdaq 5M too; no reduction factor). Lots are rounded up, so the broker minimum lot is always traded. Risk is per trade and stacks across open trades; there is no shared daily stop.
- Both versions share three helpers: Weekend Flat (closes EA trades before weekends, long breaks and US holidays), News Guard (blocks entries and closes EA trades around high-impact news) and No Opposite (optional; refuses a trade opposite an open position on the same symbol).

## Changes in this version (2026-12-15, "all 8")
- Nasdaq 5M DI filter ON by default (was OFF).
- US100 Selective ORB V3 removed (no change to the results without it).
- Added: 3 Way Gold momentum module, XAU Squeeze Momentum, US100 Month-End Flow, FOMC Gold Presser (new EA), US100 ORB New York M30, UK100 Monday dip, DMC Fresh Reaction US100, ORB Volume Profile.
- Each addition passed a fixed add-one rule on the Monte Carlo challenge sim before the set was chosen; the set itself was then picked on the same data (in-sample).

## How to read the numbers
- Native MT5 = the strategy tester (every tick, Exness prices). Python replay = the same trades replayed through the prop rules and the guard. Monte Carlo = thousands of reshuffled histories. They are different kinds of evidence and each table says which one it is.
- R = the planned loss to the initial stop. +10R at 0.5% risk is about +5% of the account.
- Development / validation / out-of-sample: the last two years are out-of-sample for the split, but several EAs were chosen after those years had been seen, so this is not untouched data.
