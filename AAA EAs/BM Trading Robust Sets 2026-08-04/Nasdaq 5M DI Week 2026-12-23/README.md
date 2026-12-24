# Nasdaq 5M DI ON vs OFF, week 2026-12-14 -> 12-19 (2026-12-23)
run.py = native Model 4, installed Best1Step EX5, $100k 0.5%, 2026-11-01 -> 12-20. RESULT: native-INVALID-fridays/ - the tester's current holiday session table
closes US indices on EVERY Friday (since 2026-12-22): 0 Friday trades in both runs, so the 12-17 long was held to the end of test. Mon-Thu entries are valid:
DI ON and DI OFF made the SAME entries 12-14, 12-15, 12-16, 12-17 (same side, same stop exits Mon-Wed). Thursday exit / Friday trade taken from the valid DI ON run of
Best 1-Step Last Week 2026-12-20 (run 2026-12-20, before the session change); DI OFF cannot differ there (DI only removes trades; DI ON took Friday's long, both flat after
Thursday's trailing exit). Week (profile R, weekend close): -1.00, +1.27, -1.00, +1.70, +2.35 = +3.32R for BOTH. Previous week differs: DI OFF 12-07 short closed by
REPLACE at -0.37R on 12-08 + extra 12-08 long -1.0R (DI ON: 12-07 short -1.0R, no 12-08 trade).

## This week 2026-12-21 -> 12-23 10:16 NY (signals.py, week.py; Dukascopy USTEC ticks, NOT native)
Signal check first: the recomputed 09:30 NY signals match the native DI ON / OFF runs on every day 12-01 -> 12-18 (14/14: same side, DI blocked 12-01 and 12-08 only).
Mon 12-21 LONG, DI agrees: both versions long 27,974.9, stopped 09:49 NY at 27,781.8 = -1.00R. Tue 12-22 SHORT, DI blocks (DI ON: no trade).
Wed 12-23 LONG, DI blocks (close only 4.1 points above the EMA12 on this feed: the broker's bar may differ). DI OFF: Tue short 27,483.4 replaced Wed 09:35 at 27,489.5
(-0.03R), Wed long 27,489.5 open, +0.62R floating at 10:16 NY. Week so far: DI ON -1.00R, DI OFF -0.42R (incl. floating). Approximation of the EA (ATR / trail on
Dukascopy bars, fills at the first 09:35 tick, no slippage).
