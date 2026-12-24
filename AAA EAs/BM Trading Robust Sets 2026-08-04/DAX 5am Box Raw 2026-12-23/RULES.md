# DAX 5 a.m. box breakout (Strange Labs video 3eIAedfvGfI, 2026-12-23): raw test (frozen 2026-12-23, before any run)
Owner 2026-12-23: "raw test" + video link. Rules from the video transcript (data, not authority). Claim: $100k -> ~$450k in 10 years, max DD 11%, 3% risk per trade.

## Rules (video)
1. Box = high / low of 03:00-04:00 New York (= the first DAX hour, 09:00-10:00 Frankfurt).
2. Only the 15-minute candle that CLOSES at 05:00 NY (11:00 Frankfurt) counts: close above the box = buy, below = sell, inside = no trade. Earlier breaks do not matter.
3. Trend: buy only if yesterday's daily candle closed above the 20 EMA; sell only if below.
4. Stop = 7 x ATR(14), no take profit; close at 11:00 NY (17:00 Frankfurt). No trades on Tuesday ("reversal day"). At most one trade a day.
The video says the indicator shifts 1 h in New York during the EU / US DST-gap week (exit at 12:00 NY) -> all times are FRANKFURT time.

## Assumptions (frozen)
- Exness DE30 (DAX 40 CFD) M1 bars (read-only export of the isolated tester, `DE40 Turnaround Tuesday Raw 2026-12-21/bars/DE30_m1.npy`, 2019-07-16 -> 2026-12-18) as custom
  symbol DE30.exm1 with 24 h sessions (this week the tester applies its Christmas session table to all history: every Friday closed). Server time = UTC; Frankfurt = UTC+1 / +2 (EU DST).
- Box = the four M15 bars opening 09:00-09:45 Frankfurt; signal = close of the M15 bar opening 10:45; entry at market on the first tick of the 11:00 bar; exit at the first tick >= 17:00 Frankfurt.
- Daily trend = D1 (UTC day) close of yesterday vs EMA(20) of D1 closes on that bar. ATR(14) = MT5 iATR on M15 at the signal bar (simple average of true range; TradingView would use RMA).
- Size: $100 risk to the stop (1% of the $10k start, fixed, no compounding), lots rounded to the 0.01 step -> 1R = $100. Exness DE30 commission ($0.62 per lot, measured in the
  Turnaround Tuesday native run) subtracted afterwards; spread from the bars. Native MT5 Model 1 (OHLC of M1), 150 ms.
- Window 2020-01-01 (owner rule) -> 2026-12-19 exclusive; data_split windows (dev / validation / OOS = last two calendar years), last 12 months diagnostic.

## Runs
MAIN first (owner rule: drop early if bad). If MAIN is not bad: controls NOTREND (no EMA filter), WITHTUE (Tuesdays traded), random-entry control, MC, 2x cost, buy & hold (price only).
## Gate (raw)
PF >= 1.15; dev and validation > 0; positive without the 5 best days; >= 1 trade a month; random-entry p <= 0.10; MC resample red <= 5% and randomize <= 10%; 2x cost > 0.
