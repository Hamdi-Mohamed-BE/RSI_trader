# Paper VWAP + 5-minute ORB - raw test rules (FROZEN 2026-12-08, before any run)

Owner: research plan E2 / E3 ("go with new strategy ideas"). Raw only, no optimisation. USTEC (Exness CFD) as the QQQ proxy, M1 data.
Papers (full text read 2026-12-08, Concretum / alexandria.unisg.ch PDFs):
- E2: Zarattini & Aziz (2023) "Volume Weighted Average Price (VWAP): The Holy Grail for Day Trading Systems" (SSRN 4631351). QQQ 1-minute,
  2018-01-02 -> 2023-09-28, $25k -> $192,656 net (+671%), MDD 9.4%, Sharpe 2.1, commission $0.0005/share, no slippage.
- E3: Zarattini & Aziz (2023) "Can Day Trading Really Be Profitable? ... Opening Range Breakout (ORB) ..." (SSRN 4416622). QQQ 5-minute,
  2016-01-01 -> 2023-02-17, $25k -> $192,806 net, 1,795 trades, win rate 24%, alpha 33%/yr, commission $0.0005/share.
Tags: [PAPER] stated in the paper, [ASSUME] our choice.

## Common
- New York time from server UTC (US DST). Regular session 09:30-16:00. No overnight positions [PAPER]. Flat at 15:55 NY: CFD quotes end at
  16:00 NY in 2020-24, so the 16:00 close is not tradable [ASSUME]. Market orders at the first tick after the decision. Weekdays only.

## E2 VWAP Trend (strategy 1)
- VWAP = session VWAP from the 09:30 M1 bar, typical price (H+L+C)/3 weighted by TICK volume (CFD has no exchange volume) [PAPER formula; ASSUME tick volume].
- First decision on the close of the 09:30 bar (09:31): close > VWAP -> long, close < VWAP -> short [PAPER].
- Exit / reverse: a 1-minute candle CLOSES on the other side of VWAP -> close and open the other side at the next bar [PAPER: "stop loss at the
  price level where a 1-minute candle closes below VWAP"; "the strategy always implied an open position, either long or short"]. Close = VWAP: no change.
- No fixed stop or target. No new entries from 15:55. [PAPER except the 15:55 flat]
- Size: notional = 1.0 x balance at entry, lots rounded DOWN ("100% of available funds ... without the use of any leverage") [PAPER].
- R in tables = net profit / 1% of balance at entry (book-keeping; there is no stop).
- Versions: VWAP (1-minute, main), VWAP5 (5-minute candles; the paper says the same strategy can use 5-minute candles), VRAND1 / VRAND2 (control:
  the real rule runs as a shadow; each real position takes a random side and exits / flips when the shadow does).

## E3 ORB 5-minute (strategy 2)
- First 5-minute candle = 09:30-09:35 (M5 bar starting 09:30). Close > open -> long, close < open -> short, open = close (doji) -> no trade [PAPER].
- Entry at the open of the second 5-minute candle (first tick at / after 09:35) [PAPER].
- Stop: long = low of the first candle, short = high of the first candle [PAPER]. Target = 10 x R, R = |entry - stop| [PAPER]. Else exit at 15:55 [ASSUME, paper EoD].
- Size: lots = min(1% of balance / loss at the stop, 4 x balance notional), rounded DOWN [PAPER: Shares = int(min(A x 1% / $R, 4 x A / P))]. One trade per day.
- Versions: ORB (main), ORBX (the paper's unconstrained-leverage case: cap 20x instead of 4x), ORAND1 / ORAND2 (control: same days, random side,
  stop at the opposite side of the first candle, 10R target).
- R in tables = net profit / 1% of balance at entry.

## Pipeline (house standard)
Native Model 4, $10k, 150 ms, 2019-07-16 -> 2026-11-28 (data_split dev / validation / OOS; standard 6m / 1y / 3y / 5y), raw gate (PF >= 1.15, dev and
validation > 0, without best 5 days > 0, >= 1 trade / month, beats random sides), random-entry control (200 copies, p <= 0.10), three-way MC, 2x cost stress,
buy & hold USTEC (cached). Report trades, trades / month and trades / day in every table.
