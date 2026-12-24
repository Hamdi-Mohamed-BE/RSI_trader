# One simple rule (monthly price vs 12-month SMA) - RAW, 2026-12-23 - REJECTED for the profile
Rules: RULES.md (Algovibes OFNHxTLYOoc). Python replay on Exness M1 month-end closes, 2020-01 -> end of data, $10k notional fixed, 1R = $100 (R = % of a $10k account).
Swap = ASSUMED annual rate calibrated on the native buy & hold runs (US500 -13.4%/yr of notional, USTEC -15.2%, US30 -12.4%, XAU -8.5%, ETH -5.7%, USDJPY 0; DE30 / UK100 use the US500 rate).

| Asset | Trades | /month | /day | In market | Net R | Gross R | Swap R | Win % | Closed DD R | Month-end DD R (gross) | Buy & hold gross R / swap R | B&H month-end DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ETHUSD | 6 | 0.07 | 0.003 | 49% | +482.7 | +541.4 | -58.7 | 33 | 78.4 | 112.2 | +997.3 / -554.4 | 76.9% |
| XAUUSD | 6 | 0.07 | 0.003 | 75% | +45.1 | +106.6 | -61.5 | 33 | 19.0 | 32.8 | +147.3 / -100.8 | 31.4% |
| USDJPY | 9 | 0.11 | 0.005 | 64% | +19.1 | +19.1 | 0 | 44 | 8.2 | 17.1 | +45.8 / 0 | 12.5% |
| USTEC | 3 | 0.04 | 0.002 | 73% | +17.5 | +118.7 | -101.2 | 100 | 0 | 13.3 | +237.9 / -212.7 | 33.2% |
| US500 | 6 | 0.07 | 0.003 | 74% | -0.7 | +82.3 | -83.0 | 50 | 20.4 | 20.4 | +141.5 / -144.8 | 25.0% |
| US30 | 5 | 0.06 | 0.003 | 73% | -18.0 | +53.5 | -71.5 | 20 | 22.2 | 13.8 | +84.6 / -113.8 | 24.0% |
| DE30 | 5 | 0.06 | 0.003 | 76% | -32.4 | +51.4 | -83.8 | 20 | 33.2 | 14.8 | +95.0 / -122.3 | 26.2% |
| UK100 | 4 | 0.05 | 0.002 | 75% | -35.1 | +46.3 | -81.4 | 0 | 35.1 | 11.5 | +46.6 / -101.8 | 26.5% |

The video's claim holds (gross): drawdown roughly halves, about half of buy & hold's return is given up. On CFDs the long swap eats most or all of it (indices net <= 0).
3-9 trades in 7 years, no stop, month-long holds over weekends -> no use for the FTMO profile (guard needs a stop; funded forbids weekend holds); too few trades for statistics.
ETH / gold results = the 2020-21 and 2024-26 bull runs. No controls run (owner rule: drop bad ideas early). BALANCE.png = cumulative net R (ETH off scale).
