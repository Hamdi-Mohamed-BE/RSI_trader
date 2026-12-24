# How the profile works together
Best 1-Step · 12 EAs · one MT5 account (FTMO 1-Step challenge or funded)

## The idea
Twelve small, mostly unrelated edges run on one account at the same small risk (0.5% of the balance per trade). No single EA passes a challenge quickly or safely on its own. Together they trade about 3-4 times a day on gold, the Nasdaq and USDJPY. Average daily correlation between EAs is close to zero, so one EA's bad day is usually not everyone's bad day.

## Markets and timing
- Asia / Tokyo: USDJPY Gotobi (00:55 UTC).
- London: USDJPY London (08:00-16:00 London). (Asia Breakout removed 2026-12-11: it failed on its documented UTC session.)
- New York open: Nasdaq 5M (09:35), Overnight Bias ORB, Selective ORB V3, ORB VP Volume Confirmed (gold), Morning Momentum, Nasdaq Efficiency Breakout (09:40-15:55 NY).
- All day / swing: EMA3 (H4), Gold Donchian Scalper (any time, M1 close beyond the 175-hour channel), Gold Breakout QL A, XAU RSI VWAP.

## Two ways the profile runs
- **Guarded (prop accounts):** every EA is built with the FTMO 1-Step guard described on the next page. Challenge or funded is chosen at install; the funded install asks the risk (default 0.5%).
- **No guard (own / broker accounts):** the same EAs without the prop guard. Every EA risks **0.5% of the current balance** per trade (Nasdaq 5M too; no reduction factor). Lots are rounded up, so the broker minimum lot is always traded. Risk is per trade and stacks across open trades; there is no shared daily stop.
- Both versions share three helpers: Weekend Flat (closes EA trades before weekends, long breaks and US holidays), News Guard (blocks entries and closes EA trades around high-impact news) and No Opposite (optional; refuses a trade opposite an open position on the same symbol).

## Changes in this version
- 2026-12-21: Gold Donchian Scalper REPLACED 3 Way Gold (owner). Guarded FTMO 1-Step: pass within 180 days 89.0% -> 90.1%, accounts lost 7.5% -> 7.1%, funded 3-year median $94.0k -> $103.9k. All numbers in this report are rebuilt on data from 2020-01-01 (owner rule 2026-12-21) and funded payouts are every 30 days.
- 2026-12-22: Nasdaq 5M and USDJPY London DI filters re-tested ON vs OFF on fresh native runs: keep both ON.
- 2026-12-15: restored to the 13-EA version (the 19-EA "all 8" test build was withdrawn). Nasdaq 5M DI filter ON by default since 2026-12-14.
- UK100 Monday dip removed (owner decision).
- 2026-12-15: Relative Strength removed (owner) - it stacked losing days on the other Nasdaq New York-open EAs (since-2019 data: funded 3-year median $61k with it vs $85k without; re-checked on 2020 data with the Donchian build on 2026-12-21: pass within 180 days 88.6% vs 90.1%, lost 9.3% vs 7.1%).
- Added: Nasdaq Efficiency Breakout (intraday Nasdaq breakout, both phases) and Relative Strength (funded phase only).
- No-guard sizing fixed to 0.5% of the current balance on every EA (before, a fixed-dollar answer at install times the 0.75 Nasdaq factor gave $75 per Nasdaq trade on a $104k account).

## How to read the numbers
- Native MT5 = the strategy tester (every tick, Exness prices). Python replay = the same trades replayed through the prop rules and the guard. Monte Carlo = thousands of reshuffled histories. They are different kinds of evidence and each table says which one it is.
- R = the planned loss to the initial stop. +10R at 0.5% risk is about +5% of the account.
- Development / validation / out-of-sample: the last two years are out-of-sample for the split, but several EAs were chosen after those years had been seen, so this is not untouched data.
