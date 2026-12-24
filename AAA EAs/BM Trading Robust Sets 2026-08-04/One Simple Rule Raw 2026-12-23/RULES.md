# One simple rule (Algovibes OFNHxTLYOoc, "I Tested One Simple Trading Rule Across Markets", 2026-01-04) - RAW, frozen 2026-12-23
Rule (from the video): at each month-end close compare price with its 12-month simple moving average of month-end closes.
Above -> long for the whole next month (signal shifted one month, no look-ahead); below -> flat (video earns 3% cash; CFD account: 0).
Long only, 1x notional, no stop, no optimisation, same rule on every asset. His claim: cuts drawdown (EEM 60% -> 24%, SPY ~50% -> mid-teens), lags buy & hold on SPY.
Our translation (Python replay on Exness M1 bars): month-end = last M1 close of the calendar month (UTC); entry / exit at that close +/- half the bar spread;
fixed $10k notional per trade on a $10k account (non-compounding), 1R = $100 (1% of the account) so R = return in %.
Swap: CFD long financing ASSUMED proportional to notional, annual rate calibrated per asset on the native buy & hold runs (same broker); DE30 / UK100 have no
native USD buy & hold -> US500 rate assumed; USDJPY native buy & hold swap = 0 (tester). Assets: USTEC, US500, US30, DE30, UK100, XAUUSD, USDJPY, ETHUSD.
Test window 2020-01-01 -> end of data (warm-up months before 2020 allowed; indices start 2019-07, first signal 2020-07). Compared with buy & hold, same window.
FTMO note: no stop and month-long holds (weekends) - not usable in a funded FTMO profile as is.
