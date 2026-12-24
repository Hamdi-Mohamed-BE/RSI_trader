# XAU RSI VWAP
XAUUSD · H1 · magic 926400006 · long only

## How it works
It buys gold when an RSI measured on the daily VWAP crosses up out of a deep oversold level, and takes a quick 0.5R target.

## Rules as coded
1. VWAP rebuilt from completed H1 bars, reset at each UTC day (tick volume if real volume is missing). Live, the broker's offset from UTC is measured and rounded to 15 minutes, so the reset is at 00:00 UTC on any server (audit fix H10, 2026-12-11; before, it reset at the broker's midnight).
2. RSI(16) of that VWAP series [InpRSILength=16].
3. Buy when the previous RSI value is ≤ 18 and the newest crosses above 18 [InpOversold=18], checked at each new H1 bar. Long only; InpOverbought=80 is not used for entries.
4. Stop below the lowest low of the previous 5 H1 candles minus 0.10 × ATR(14) [InpStopMode=1 SWING, InpSwingLookback=5, InpStopBufferATR=0.10].
5. Target 0.5R [InpExitMode=2, InpRewardRisk=0.5]; 100% closed at the target [InpSignalClosePercent=100].
6. Break-even ON at +0.75R, locking 0.05R [InpUseBreakEven=true, InpBreakEvenAtR=0.75, InpBreakEvenLockR=0.05]. This is beyond the target, so it does not fire in normal fills.
7. ATR trailing OFF [InpUseATRTrailing=false]; no time exit [InpMaximumHoldingBars=0]; all sessions [InpSession=0]; the spread-points filter is off [InpMaximumSpreadPoints=0], but an entry is skipped when the spread is above 10% of the stop distance (audit fix H10, protects against rollover spreads).
8. Risk [InpRiskPercent=0.5] % of equity.

## In this profile
- 0.5% risk.

## Known weaknesses
- A 0.5R target needs more than about 67% winners just to break even, and costs eat a large share of each win.
- It failed the 2026-11-05 keep rule on its own (PF 1.06; the development period was negative); it was kept at the owner's request.

## Audit fix H10: before vs after (native MT5, this EA alone, $100k, 0.5%)
- Exness prices 2019-01 to 2026-12 (UTC server, as tested): old code 412 trades (4.3 / month, 0.20 / day), +$5,032, PF 1.08, closed DD 8.97%; fixed code 410 trades, +$5,312, PF 1.08, closed DD 8.74%. Only the spread cap acts here (2 losing 2019 entries skipped).
- FTMO prices 2021-08 to 2026-11 (UTC+2/+3 server, Model 1 from FTMO's own bars): old code (broker-day reset) 294 trades (4.6 / month, 0.21 / day), +$9,371, PF 1.21, closed DD 6.66%; fixed code 286 trades (4.5 / month, 0.21 / day), +$16,401, PF 1.40, closed DD 3.03%. Only 132 entries are the same: the reset day is what changes the trades.
- The spread cap never triggered on the FTMO bars (they do not hold rollover spread spikes), so its live effect is not measured. One EA, in-sample.

