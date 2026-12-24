# FX month-end hedge flows (Melvin & Prins 2015): raw test (frozen 2026-12-21, before any run)

Owner 2026-12-21: "let's try the forex ideas one by one" (idea #2 first). Source: Melvin, M. & Prins, J. (2015), "Equity hedging and exchange rates at the London
4 p.m. fix", Journal of Financial Markets 22. Claim: foreign investors re-hedge their US equity holdings at month end; when US equities outperformed foreign equities
over the month, they sell USD around the London 4 p.m. (WM/R) fix on the last trading day, and the USD weakens into the fix (and the reverse when US equities lagged).
The paper's exact window / sizing are not copied; the rules below are ours, frozen before any run.

## Rules (MAIN)
- Day: the last weekday (Mon-Fri) of each calendar month (London date). No holiday calendar (a closed market simply gives no trade).
- Signal at 14:00 London: S = month-to-date return of US500 minus the average month-to-date return of DE30 and UK100. Month-to-date = last M1 close before 14:00 London
  divided by the last daily (broker / UTC day) close of the previous month, minus 1.
- S > 0 (US ahead) -> sell USD; S < 0 -> buy USD. EURUSD / GBPUSD: sell USD = buy the pair; USDJPY: sell USD = sell the pair.
- Entry at market at the first tick at or after 14:00 London. Stop = 3 x ATR(14) of the closed H1 bars; no target. Exit at the first tick at or after 16:05 London
  (after the 15:58-16:02 fix window). One trade per pair per month. Risk 1% of balance to the stop, lots rounded UP (broker minimum if smaller).
- Main pairs: EURUSD and GBPUSD (each run separately, $10,000). Secondary pair: USDJPY (same signal).

## Assumptions (frozen)
- Exness tester symbols EURUSD / GBPUSD / USDJPY / US500 / DE30 / UK100; server clock = UTC; London = UTC+1 from the last Sunday of March 01:00 UTC to the last Sunday
  of October 01:00 UTC. DE30 + UK100 average = proxy for "foreign equities" (no MSCI ex-US index in the tester). Index returns are in local currency.
- Native Model 1 (M1 OHLC) for every run, Model 4 (real ticks from 2026-01, generated before) confirmation of MAIN_EURUSD and MAIN_GBPUSD; 150 ms, 2020-01-01 -> 2026-12-19 (owner: every new test starts 2020-01-01); data_split windows
  (development / validation / OOS = last two calendar years); last 12 months diagnostic. R = net / 1% of the balance at entry.
- EA: `EA/FX Month End Hedge Research EA.mq5` (new, this study).

## Runs
- MAIN_EURUSD, MAIN_GBPUSD, MAIN_USDJPY.
- LOCAL (sensitivity): local index only (EURUSD vs DE30, GBPUSD vs UK100).
- Controls: EVERYDAY = the same signal and window on every OTHER weekday (not month end); RAND1 / RAND2 = month-end days with a random direction (seeds 1, 2);
  random-entry control (robustness.random_entry_control, 200 copies: same London window and stop on random weekdays, from the read-only M1 export).
- Diagnostic: POST = after the fix, the opposite direction 16:05 -> 18:00 London (reversal claim); THRESH = MAIN only when |S| >= 2%.

## Gate (raw, per pair; EURUSD + GBPUSD combined is the headline)
PF >= 1.15; development and validation both > 0; positive without the 5 best days; beats EVERYDAY and both random-direction runs; random-entry p <= 0.10;
three-way MC resample red <= 5% and randomize <= 10%; 2x costs total > 0. Frequency is low by design (~1 trade a month per pair) - reported, not a gate.
Buy & hold on the same pairs is reported (pipeline rule). No optimisation without approval.

## Outcome (2026-12-21) - DROPPED by the owner rule "if idea looks bad from start drop it"
Native Model 1 MAIN, 2020-01-01 -> 2026-12-19, $10k, 1%: EURUSD 75 trades (0.9/month) -5.94% PF 0.71; GBPUSD 75 -0.15% PF 0.99; USDJPY 75 -2.16% PF 0.87.
8 month ends skipped (an index closed: UK bank holidays, 31 Dec DE, Good Friday). Controls / sensitivities not run (stopped). Nothing built.
