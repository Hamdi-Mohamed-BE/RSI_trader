# E13 Nasdaq "wide yesterday" morning long (frozen 2026-12-21, before any run)

Source: Algovibes Kztnv63U6AE (AI search on NQ 1-minute 2020-2026; transcript here, data not evidence). His final model is a random forest (15 inputs, not published)
and cannot be reproduced. The SIMPLE rule he reports as the most balanced survivor of 313 rule configurations: "bought from 10:01 until noon after a wide
previous session ... wide means yesterday's high to low range exceeded 1.2 times its recent median range". Validation (his 2nd 20% block) +$23,910 on 108 trades
vs buying every morning -$25,270; discovery / validation Sharpe 0.87 / 0.83. Its holdout result is NOT reported (only the forest's: +$39k, CI incl. 0).
Other plan items read the same day and NOT tested: E10 (fair price theory, loses in his own test), E11 (trendline H4, edge = Nasdaq rally), E12 (market structure, look-ahead + overfit).

## Rules as tested (Exness USTEC CFD, M1, New York clock with US DST; tester server = UTC)
1. Yesterday's range = high - low of the previous NY cash session (09:30-16:00 M1 bars). Recent median = median of the 20 cash sessions before yesterday (assumption: 20).
2. Wide = yesterday's range > 1.2 x that median. Needs 21 completed sessions (warm-up).
3. If wide: buy at market at the first quote at/after 10:01 NY; sell at the first quote at/after 12:00 NY. No stop, no target, one trade a day, weekdays.
4. Size 1x notional (lots = balance / (price x contract), rounded down); 1R = 1% of the balance (= a 1% price move).
Half days (cash close 13:00) count as sessions (assumption).

## Variants (native Model 4, 150 ms, $10k, 2019-07-16 -> 2026-12-19; windows from data_split)
| Key | Change |
|---|---|
| E13_MAIN | rules above |
| E13_ALL | control: buy every morning (no filter) |
| E13_NOTWIDE | control: buy only when NOT wide |
| E13_W10 / E13_W15 | sensitivity: threshold 1.0x / 1.5x |
Random-entry control (same 10:01 -> 12:00 hold on random days), three-way MC, 2x cost, without best 5 days, buy & hold. Gate = pipeline raw gate.
