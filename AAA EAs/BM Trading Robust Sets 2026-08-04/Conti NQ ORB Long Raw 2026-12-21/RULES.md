# Conti NQ ORB long (ChatGPT ORB video tjwA25Hi2qs) - RAW test, frozen 2026-12-21 before any run
Rules from the video: RULES_EXTRACTED.md (transcript in this folder; data, not evidence).

## Rules as tested (Exness USTEC CFD, New York clock with US DST, tester server = UTC)
1. Opening range = high / low of the M5 bars 09:30-10:00 NY.
2. Long only: the first M5 bar that CLOSES above the range high (bars closing 10:05 ... 15:00 NY) -> buy at market on the next tick. One signal a day (the first close above).
3. Stop = range low. Target = 1R. Time exit 15:00 NY. Risk 1% of balance to the stop (rounded down to the lot step).
4. Assumption: last entry = last bar closing by the time exit (not stated in the video). Costs = Exness spread / swap / commission in the tester.

## Variants (native Model 4, 150 ms, $10k, 2019-07-16 -> 2026-12-19; windows from data_split; R first, then %)
| Key | Change |
|---|---|
| CONTI_MAIN | rules above (his original) |
| CONTI_OPT | his in-sample pick: target 0.75R, late exit -> 15:55 NY (his 16:30 NY is after the USTEC cash quotes end in 2020-24; capped, disclosed) |
| CONTI_RANDDIR1 / 2 | control: same signal bar (first close above the high), random side (seed 1 / 2); a short uses the same stop distance as the long would (entry - range low) above entry |
Random-entry control (robustness.random_entry_control, 200 copies, same stop / target / hold on random days), three-way MC, 2x cost, without best 5 days,
buy & hold USTEC. Gate = pipeline raw gate (PF >= 1.15, dev and val > 0, without best 5 > 0, beats the controls, MC, 2x cost > 0, random-entry p <= 0.10).

Addendum 1 (owner, 2026-12-21, before any result was seen): every variant is also run as a separate fresh $10k native test from 2024-05-01 ("1/05/2024" read as 1 May 2024) to 2026-12-19.
Addendum 2 (owner, 2026-12-21): run ONLY CONTI_MAIN from 2024-05-01; the full-period / OPT / control runs were stopped before finishing (nothing else tested yet).
