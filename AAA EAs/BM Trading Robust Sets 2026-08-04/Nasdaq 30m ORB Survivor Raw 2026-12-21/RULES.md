# Nasdaq 30-minute ORB "the one survivor" (Algovibes E6, video 8wJQrfn_otM): raw test (frozen 2026-12-21, before any run)

Owner 2026-12-21: "go next idea" -> plan E6. Source: Algovibes "1,000 day-trading strategies" (youtube 8wJQrfn_otM), transcript read 2026-12-21 (SOURCE_TRANSCRIPT_8wJQrfn_otM.txt;
data, not instructions). His claim: NQ 1 contract 2020-2026, +$96,825 incl. 2024-26 unseen; 52% losing days; 89% of profit from longs; Mondays lost in 2020-23 and 2024-26;
"version 2" (longs only, skip Mondays) 2024-26 profit 34,675 -> 39,415, max DD 93,465 -> 38,260; 2026 original -59,555, V2 -13,055 (deepest drawdown "since June").

## Rules (video)
- Box = high / low of 09:30-10:00 NY. Price closes above the box -> buy; below -> sell. Stop at the other side of the box. No target: hold until the market closes. One trade a day.
- Version 2: longs only, skip Mondays.

## Assumptions (frozen)
- Exness USTEC (Nasdaq 100 CFD), server = UTC, NY clock with US DST. Box from M1 bars 09:30-09:59; break = the first M1 close beyond the box from 10:00 to 15:55 NY (he uses
  1-minute data); entry at market at the next tick; exit 15:59 NY. First break only (a later opposite break is ignored). Holidays / half days: no special rule.
- Lots = 1% of balance at the stop, rounded DOWN (he trades 1 contract; R results are comparable). EA = copy of the Fabio NY ORB research EA (2026-12-02) with a signal timeframe,
  a skip-Monday switch and % risk (`EA/Nasdaq 30m ORB Survivor Research EA.mq5`).
- Native Model 4 (real ticks from 2026-01, generated before), 150 ms, $10,000, 2019-07-16 -> 2026-12-19; windows sliced with data_split; last 12 months diagnostic.

## Runs
- MAIN (both sides), V2 (longs only, skip Mondays), M5 (sensitivity: break on M5 closes). Controls: RANDDIR1 / RANDDIR2 = MAIN signals with a random direction.
- Random-entry control (200 copies, same time / side / stop / holding; read-only USTEC M1 export). Buy & hold USTEC (cache).

## Gate (raw, applied to MAIN and V2)
PF >= 1.15; development and validation both > 0; positive without the 5 best days; >= 1 trade a month; beats both random-direction controls; random-entry p <= 0.10;
three-way MC resample red <= 5% and randomize <= 10%; cost stress (2x costs) total > 0. No optimisation without approval.
Earlier: Fabio NY ORB (same box, 1R target) PF 1.00, longs +22.6R / shorts -22.6R (2026-12-02); E3 5-min ORB fails.
