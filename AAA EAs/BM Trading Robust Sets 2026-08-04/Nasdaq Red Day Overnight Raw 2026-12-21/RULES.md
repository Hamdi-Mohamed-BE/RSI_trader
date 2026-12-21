# E8 Nasdaq red-day overnight (frozen 2026-12-21, before any run)

Source: Algovibes 3l5YrQl9mnk (2026-11-18) reviewing Matteo Conti's free video "This market anomaly pays while you sleep" (transcript in this folder; data, not evidence).
Stated rule: "Buy Nasdaq futures at 5:00 p.m. Chicago time only after a red day. Sell at 3:00 a.m." Algovibes: $138k on 1 NQ since 2021 after costs,
random nights averaged $84k (about 1 in 20 as good), every year positive incl. 2020, worst stretch -$24k.

## Rules as tested (Exness USTEC CFD, M1, New York clock with US DST; tester server = UTC)
1. Red day: the cash close (last M1 bar ending by 16:00 NY) is BELOW the previous trading day's cash close. (Assumption: "red" = close to close.)
2. Buy at market at the first quote at/after 18:00 NY (= 17:00 Chicago, the futures reopen) on the red day's evening; a Friday red day buys at the Sunday 18:00 NY reopen.
3. Sell at the first quote at/after 04:00 NY (= 03:00 Chicago) the next morning. No stop, no target. One position at a time.
4. Size: 1x notional (lots = balance / (price x contract size), rounded down). 1R = 1% of the balance at entry (= a 1% price move). No compounding effect on R.
5. A signal not filled by 09:30 NY the next day is dropped (holiday closures). Half days: the last cash bar of the day is the close.

## Variants (one native run each, Model 4, 150 ms, $10k, 2019-07-16 -> 2026-12-19, windows from data_split)
| Key | Change |
|---|---|
| E8_MAIN | rules above |
| E8_OC | red = cash close below the 09:30 open of the same day |
| E8_ALL | control: every night (no red filter) |
| E8_GREEN | control: after green (close >= prior close) days |
Random-entry control (robustness.random_entry_control, 200 copies, same 18:00 -> 04:00 hold on random nights), three-way MC, cost stress 2x,
without the best 5 days, buy & hold USTEC. Gate = pipeline raw gate (PF >= 1.15, dev and val > 0, without best 5 > 0, MC, 2x cost > 0, random-entry p <= 0.10).
Note: the CFD charges swap every night (futures do not); results are shown net and before swap.
