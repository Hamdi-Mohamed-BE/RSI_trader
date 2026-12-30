# Top Stocks System - raw test (frozen 2026-12-30, before any run)
Owner 2026-12-30: buy only the top (1-5) companies of the US100 / S&P 500, $100 each (also $1,000), update the list weekly / monthly / yearly, buy and hold or ATR /
trailing stops; "test both [market cap / momentum], pick best"; start 2015; research only. This file = the RAW MAIN rules; the grid (top 1-5, update speed, momentum,
stops) is stage 5 and needs the owner's go.

MAIN (raw):
1. Universe on each ranking date = S&P 500 members on that date (fja05680/sp500 point-in-time history -> no survivorship bias).
   US100 version = those members whose SEC-listed exchange is Nasdaq (approximation: Nasdaq-100 = largest non-financial Nasdaq companies; the top 5 are always S&P 500 members).
2. Rank = market cap on the last trading day of each month: split-adjusted close x shares outstanding from the latest SEC filing filed on or before that day
   (dei EntityCommonStockSharesOutstanding, else us-gaap CommonStockSharesOutstanding, else weighted diluted shares), original filing value, corrected for splits after the
   report date; one line per company (Alphabet GOOGL/GOOG once; FB = META). Berkshire (no SEC share field after 2011): B-equivalent shares linearly 2.46e9 (2015) -> 2.16e9 (2026) ASSUMED.
3. Hold the TOP 3. Start 2015-01-02 with $100 per stock ($300; $1,000 per stock = same % with fractional shares).
4. Monthly update at the next trading day's open: a name that left the top 3 is sold; the money buys the new name(s) in equal parts. Names that stay are NOT trimmed (buy and hold).
5. Prices: Yahoo daily OHLC with dividends reinvested (total return: open x AdjClose / Close). Cost 0.05% per buy / sell, no commission. No stops.
6. Benchmarks (pipeline rule): buy and hold SPY and QQQ total return over the same dates.
Results: total and yearly %, CAGR, max drawdown (daily close), Sharpe (daily, annualised), changes = trades, trades per month / day. No stop -> no R unit; results in % and $.
Period 2015-01-02 -> latest data (owner chose 2015; the 2020 rule was relaxed by the owner for this idea).

Addendum 1 (2026-12-30, after the first run, BEFORE any result was used): the first run had a split-adjustment bug (market cap divided by later splits; holdings GE / YUM / GRMN
in 2017-19, AAPL missing) -> kept in bugged-first-run/. Fixed formula: mcap = split-adjusted close x reported shares x splits after the report date. Share data: the three SEC
fields are merged (dei preferred per end date; XOM only had dei for 2026), values > 5x off the company's own median are dropped (filing typos: YUM 367T, GRMN x1000),
Alphabet (files from 2016-02) uses its first count back-filled before that. Checked: top lists 2015 AAPL / GOOGL / MSFT / XOM / BRK.B area, 2026 AAPL / GOOGL / MSFT / NVDA.
