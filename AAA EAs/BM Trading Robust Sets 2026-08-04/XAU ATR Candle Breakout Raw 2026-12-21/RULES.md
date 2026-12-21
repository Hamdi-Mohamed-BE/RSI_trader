# G11 ATR Candle Breakout Gold - raw test (frozen 2026-12-21, before any run)
Source: AlgoTradingHub template 33026 "ATH ATR Candle Breakout Gold" (owner's login, Source view read 2026-12-21, read only).
- XAUUSD, on each H1 close (UTC): range (high - low) > 2.5 x ATR(200, simple) of the bar before the signal bar.
- Bullish and close within 25% of the range from the high -> buy at market. Bearish and close within 25% from the low -> sell.
- Stop 0.5% of price, target 3.5% of price (7R). No time exit, no trailing. No position check in the template: several positions can be open (hedging).
- Risk: template $100 fixed; here 1% of balance per trade on $100,000 (only the size differs), results in R per trade from the initial stop.
EA: ATR Expansion Research EA (G3 study, unchanged source / EX5): InpMult 2.5, InpAtrBars 200, InpWickPct 0.25, InpSLPct 0.5, InpTPPct 3.5, InpOnePosition false.
Difference: stop / target are measured from the fill, the template measures from the signal close.
Test: native MT5 Exness XAUUSD Model 4, 150 ms, 2020-01-01 (owner rule) -> 2026-12-19; ticks generated before 2026. Controls: same signals with a random side (2 seeds). Buy & hold gold.
Splits: data_split.research_split (OOS = last two years). Gate as in PIPELINE.md stage 3 / 4. Then the same trades on Dukascopy real ticks (MT5 vs Python Ticks 2026-12-21 method).
Prior knowledge (disclosed): BM Trading's EA with the same entry and a 2% target made +77.9R PF 1.11, closed DD 76.8R since 2020 (Model 1), 2021 -34R.
