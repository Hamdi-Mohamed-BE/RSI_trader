# ETH 30-day trend (Algovibes 2xy1bswjIyQ + forward test p91tD0eNbSo) - raw test, frozen 2026-12-23 before any run

Source (transcript here, data not authority): daily ETH; momentum = today's close / close 30 days ago - 1; long if > 0, short if < 0; hold until it
flips; the position changes at the NEXT day's open (no look-ahead); 1x, no leverage; Binance spot fee 0.075% per side. His forward test from the
publication day (p91tD0eNbSo): beat buy-and-hold, but with an "uncomfortable" equity curve.

## Our test (native MT5, isolated tester, Exness ETHUSD CFD)
- EA = the existing audited `BTC Time Series Momentum Raw 2026-10-21` EA, UNCHANGED (source copied here), run on ETHUSD with
  InpMode=1 (long/short), InpLookbackDays=30, InpVolTarget=false, InpMaxLeverage=1.0 (1x equity notional at each flip), InpRebalanceBand=100
  (no resizing between flips). The signal is read on the first tick of each new D1 bar from the last 31 completed daily closes (Exness crypto
  trades 24/7, so 30 bars = 30 calendar days) and executed at market on that tick = next day's open.
- Costs = Exness spread + commission + daily swap (CFD overnight financing, NOT in his spot model).
- MAIN = long/short (his rule). Then (only if MAIN is not bad): LF long/flat, buy & hold (mode 2), random long/flat control (mode 4).
- Native Model 1 (M1 OHLC; daily signal) on H1 chart, $10,000, 150 ms, 2020-01-01 -> 2026-12-19. 1R = 1% of balance at entry (no stop).
- After the run: check trades per weekday (tester holiday-session issue 2026-12-22).
