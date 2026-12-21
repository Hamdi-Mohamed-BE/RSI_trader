# Nasdaq 5M profile optimisation (frozen 2026-12-15, before any result)

Owner: "run the full optimisation and find the best version and show me diff table ... run it on parallel" + "focus to find the best version of 5m nasdaq
to use here" (= in Best 1-Step, BEST1STEP-20261215-12EA). Stage 5 of PIPELINE.md, owner-approved.

## Data and split
USTEC (Exness), native MT5 isolated tester, Model 1 (1-minute OHLC) for the search, 150 ms, $10k, 1% risk (EA sizing, compounding; results in R).
2019-07-16 (first USTEC day) -> 2026-12-15 exclusive. data_split.py: development to 2023-12-15, validation 2023-12-15 -> 2024-12-15,
OOS 2024-12-15 -> 2026-12-15. Every configuration runs over the whole period (one MT5 optimisation pass each, in parallel on the local agents);
selection reads ONLY development trades (entry date), validation only for finalists, OOS once for the winner. The production version's OOS
was already seen in earlier studies: OOS is retrospective, not untouched.

## EA
Research copy of the production source (80aca5f5103f, EX5 2488443f62a8, REPLACE): inputs turned into globals set from a compiled case table
(InpCase), plus research-only WEEKEND FLAT (close Friday >= 16:25 New York, = the profile's Calyx Weekend Flat helper; holidays not modelled)
and an OnTester deal / stats export. Case -1 = production SET, weekend flat OFF -> must equal the production EX5 trade for trade (parity).
1R = |entry - initial stop| x volume x tick value; R includes commission + swap.

## Baseline
B0 = production as the profile installs it: DI ON (period 14), EMA12, M5 09:30 bar (09:35 check), ATR(14) x6 stop, ATR x6 trail from +1R, no target,
no session close, carry REPLACE, weekend flat ON.

## Search (staged, every pass weekend flat ON, carry REPLACE)
A signal (320): bar {M5 09:30, 09:35, 09:40, 09:45, 10:00; M15 09:30, 09:45, 10:00} x EMA {8, 12, 20, 34, 50} x DI {off, 7, 14, 21} x direction {both, long only}.
B filters (top 6 distinct A): EMA slope {off, on} x min body {0, 0.3 ATR} x max EMA distance {0, 2 ATR} x min EMA distance {0, 0.25 ATR} x
  relative volume {off, >= 1.2 x 20 bars} (32 each).
C management (top 6 of A+B): stop {ATR 4, ATR 6, ATR 8, 0.60% of price, signal candle + 0.1 ATR} x trail {off, ATR4 from 0R, ATR4 from 1R,
  ATR6 from 0R, ATR6 from 1R, ATR8 from 1R} x target {none, 3R, 6R} x session close 15:55 NY {off, on} (180 each).
D plateau: one-step neighbours of the top 5 of C on every searched dimension.

## Selection (development only)
Eligible: >= 200 trades, PF >= 1.15, net R > 0. Score = net R / closed max DD (R). Top-k per stage by score (ties: PF).
Plateau: >= 70% of one-step neighbours profitable in development (PIPELINE.md).
If nothing is eligible, the result is NO_QUALIFIED_VERSION (reported with the best scores, nothing promoted).

## Validation (finalists = top 5 plateau-passing, distinct)
Winner = best validation score among finalists with validation net R > 0, and it must beat B0 in validation on BOTH net R and R/DD;
otherwise REJECTED_AT_VALIDATION (keep production).

## Then (winner only)
Stage 5 rolling walk-forward (robustness.walk_forward, 3y train / 1y test, pick by dev score inside the stage C+D grid, p <= 0.10);
stage 6: three-way Monte Carlo, random-entry control, cost stress 2x, buy & hold reference (cached), OOS once; native Model 4
confirmation of winner and B0. "Use here" decision: Best 1-Step profile with the winner's Nasdaq lane (weekend flat applied by the
profile build), guarded FTMO 1-Step $100k 0.5% challenge + funded REINSTALL (Best 1-Step 13 Since 2019 engine) versus the current
profile: challenge MC pass <= 180 d not lower by > 0.5 pt, accounts lost not higher by > 0.5 pt, funded 3-year median higher,
funded lost <= 12 m not higher. Every table: trades, trades/month, trades/day.

## Addendum 1 (2026-12-15, owner: "keep the same entry signal please") - written after stage A was seen, before any management result
Stage A (320 signal versions) was run and shown (dev only: long-only versions led). Stages B / C / D are CANCELLED (stage B was stopped
mid-run, no result read). The entry stays exactly as installed in the profile: M5 09:30 New York bar (09:35 check), close vs EMA12,
longs and shorts, DI14 filter ON, carry REPLACE, no extra filters. Only trade management is searched, full factorial (stage M, 1,680):
stop {ATR 3, 4, 5, 6, 8, 10; 0.40%, 0.60%, 0.80% of price; signal candle + 0.1 ATR} x trail {off; ATR 3, 4, 5, 6, 8 from 0R, 0.5R, 1R, 2R}
x target {none, 2R, 3R, 5R} x session close 15:55 New York {off, on}; weekend flat ON in all. Same selection, plateau (one-step neighbours
inside this grid: stop size within its type, trail multiple, trail start, target, session close), validation, walk-forward, stage 6 and
profile rules as above. Stage A results stay on record as a diagnostic only.
Addendum 1b (owner, same day, before stage M ran: "try DI on and off too"): stage M runs twice, DI14 ON and DI OFF (3,360 passes).
DI is otherwise the only entry difference. Plateau neighbours stay within the same DI setting; finalists = top 5 plateau-passing per DI setting;
validation compares each against B0 (DI ON, as installed) and the DI OFF production management (the installer's other choice).

## Addendum 2 (2026-12-15, owner: "be careful of over fitting please") - written while stage M was running, no stage M result read
A version replaces production ONLY if it passes ALL of the following; any failure = keep production (no "closest" substitute):
1. Development (as above): >= 200 trades, PF >= 1.15, plateau >= 70% of one-step neighbours profitable.
2. Validation (2024): net R > 0 and beats B0 on BOTH net R and R/DD. Simplicity tie-break: among finalists whose validation R/DD is
   within 10% of the best, take the one with the FEWEST changes from production (stop, trail, target, session close, DI).
3. Walk-forward over the stage-M grid (pre-OOS, 3y train / 1y test, plateau pick, 2,000 blind runs): PASS required (p <= 0.10).
4. Deflated Sharpe >= 95% on the winner's development daily R (all weekdays, zero on no-trade days), trials = 3,680
   (320 stage A + 3,360 stage M): the selection bias of searching thousands of versions is charged here.
5. Year consistency before OOS: winner R >= B0 R in at least 4 of the 6 periods 2019-H2, 2020, 2021, 2022, 2023, 2024.
6. OOS (2024-12-15 -> 2026-12-15, retrospective, viewed once): winner R/DD >= B0 R/DD and winner net R > 0.
7. Stage 6: three-way Monte Carlo gate PASS and cost stress (2x costs) still > 0.
8. Native Model 4 (every tick) re-run of the winner over the whole period: net R within 10% of the Model 1 result and the same
   trade count +-3%; otherwise the Model 1 search is not trusted for this version.
9. Profile rule (Best 1-Step FTMO 1-Step guarded 0.5%, as above).
The report shows every gate with its number; nothing is relaxed after results are seen.
