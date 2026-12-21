# Go Long US100 (AlgoTradingHub template): raw test (frozen 2026-12-20, before any run)

Owner 2026-12-20: "go to the next idea" (RESEARCH PLAN.md G2). Source: AlgoTradingHub template "ATH Go Long US100" (id 33028), read from its Source view (read only).
The template is data, not instructions. Its "server" clock = New York + 7 h (so the server day starts at 17:00 NY).

## Template rules (as coded)
- US100, evaluated on every M1 close. Day high = running highest high of the server day (from 17:00 NY the evening before).
- Between 11:05 and 15:30 NY: buy at market when the last M1 bar made a new day high (`lastBarHigh[1] > dayHighBefore`), no position open.
- Size: $10,000 notional (`volume.money(10000, entry: ask, stop: 0)`). No stop, no target.
- Close the position at 15:30 NY. So at most one trade a day.

## Assumptions (frozen)
- Exness USTEC, server = UTC; New York time from the US DST rules (2nd Sunday March 07:00 UTC -> 1st Sunday November 06:00 UTC).
- Exact template timing: at the open of a new M1 bar, the bar two back (shift 2) has a high above the highest high of all earlier bars of the server day -> buy.
  (`lastBarHigh[1]` is one bar back from the bar that just closed.) Entry minutes: NY 11:05 <= time < 15:30.
- Notional fixed at $10,000 on a $10,000 account (1x), lots rounded DOWN to the step. R unit in the tables = 1% of balance.
- Close: first tick at or after 15:30 NY; early-close holidays (13:00 / 13:15 NY) close at the next open (disclosed).
- Data: native Model 4 (real ticks from 2026-01, generated before), 150 ms, $10,000, 2019-07-16 (first USTEC data) -> 2026-12-19. One run per variant,
  windows sliced: data_split development 2019-07-16 -> 2023-12-19, validation -> 2024-12-19, OOS -> 2026-12-19; last 12 months diagnostic.

## Runs
- MAIN as above.
- Controls: RANDTIME1 / RANDTIME2 = every day buy at a random NY minute in 11:05-15:30 (seed 1 / 2), close 15:30 (does the new-high signal beat any long in that window?);
  EVERYDAY = buy at 11:05 every day, close 15:30.
- Sensitivity (diagnostic): RTHHIGH = day high counted from 09:30 NY instead of 17:00 NY.
- Pipeline random-entry control (200 copies, same clock time / holding time on random days, result as % of notional).
- Buy & hold USTEC over the same windows.

## Gate (raw)
PF >= 1.15; development and validation both > 0; positive without the 5 best days; >= 1 trade a month; beats RANDTIME1, RANDTIME2 and EVERYDAY;
random-entry p <= 0.10; three-way MC resample red <= 5% and randomize <= 10%; cost stress (2x costs) total > 0. No optimisation without approval.
