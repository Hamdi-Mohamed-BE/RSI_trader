# XAU News Rebuild - RAW results (2026-12-09)

Owner request: rebuild the gold news bots (NFP, CPI, FOMC only) in a less over-fitted, more realistic way; stop after the raw test.
Rules frozen first in `RULES.md` (sha256 afce9c36... after the pre-result R clarification). Nothing optimised, built, installed or pushed.

## What changed vs the old News Pulse bots
- One rule set per style for all three events, distances in units of A (pre-release M1 ATR), round numbers, nothing searched.
- 347 official releases 2016-01 -> 2026-12-04 (`calendar.json`), instead of about 35 fitted on.
- Dukascopy real ticks (bid / ask, ms) around every release + 347 matched non-event days (694 windows, 275 MB, 0 missing; 5 Good Friday releases have no gold trading and are skipped).
- Fills: real bid / ask, 1 s order latency, stop fills 0.25 s after the trigger and never better than the level, FTMO commission $3 / lot / side.
- Evidence type: Python replay on real ticks (not native MT5). Engine audited trade by trade (see Audit).

## Results (net R after spread, slippage and commission; $10k at 0.5% per trade, lots rounded down)

Splits: development 2016-01-08 -> 2023-12-05, validation -> 2024-12-05, OOS -> 2026-12-05 (data_split.py). Last 12 months = 2025-12-05 -> 2026-12-05.

| Style | Trades | /month | /day | Win % | PF | Net R | Avg R | Max DD R | Dev R | Val R | OOS R | Last 12 m R | $10k at 0.5% | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 Straddle (pre-release stop orders) | 502 | 3.84 | 0.176 | 24.7 | 0.24 | -541.2 | -1.078 | 541.2 | -339.5 | -92.3 | -109.4 | -53.7 | -92.0% | FAIL |
| S2 Breakout (first release candle) | 236 | 1.80 | 0.083 | 29.7 | 0.64 | -61.3 | -0.260 | 64.6 | -42.2 | -7.4 | -11.8 | -8.2 | -25.6% | FAIL |
| S3 Pullback (after first 5 min) | 163 | 1.25 | 0.057 | 33.1 | 0.65 | -37.3 | -0.229 | 41.0 | -29.4 | -3.6 | -4.2 | +0.6 | -16.5% | FAIL |
| **S4 FOMC press conference** | **68** | **0.52** | **0.024** | **58.8** | **1.94** | **+16.4** | **+0.241** | **3.9** | **+4.7** | **+4.0** | **+7.7** | **+1.4** | **+7.3%** (DD 1.9% closed / 2.0% floating) | **PASS** |

Balance graph: `BALANCE.png`.

### Per event type (net R / trades)
- S1: NFP -206.3 / 196, CPI -191.6 / 168, FOMC -143.3 / 138: every event type loses.
- S2: NFP -27.5 / 91, CPI -29.1 / 90, FOMC -4.7 / 55.
- S3: NFP -25.1 / 72, CPI -13.3 / 52, FOMC +1.1 / 39.
- S4 (FOMC only): per year R 2016 -0.3 (2 trades), 2017 +2.7, 2018 +2.1, 2019 -3.3, 2020 +0.6, 2021 +1.6, 2022 +1.8, 2023 +0.1, 2024 +4.7, 2025 +4.0, 2026 +2.5.

### Why the release-second styles lose (the realism finding)
- **S1 straddle with fills exactly at the order price would make +344R (+0.69R per trade)**, which is what a generated-tick tester shows.
  With real ticks, the orders fill after the price has already jumped: entry slippage averages 1.3R (median 0.3R, 10% of trades > 4.5R), and the
  spread widens from ~$0.3-0.7 to a median $1-11 in the first minute. Result -541R. This explains why the old news bots looked good in the tester.
- Same picture for every offset (1A -541 -> -610R, 3A -383R) and for OCO (-382R). Latency does not change S1 (orders rest before the release).
- S2 / S3: the release direction does not continue reliably after the first candle / 5 minutes. They lose before extra costs, are beaten by random
  directions (S2 one seed -23R vs -61R; S3 two seeds positive), and random entries at the same times do as well (p 0.69 / 0.65).

## S4 FOMC press conference - gate details
- Rule: anchor = bid at 14:30 New York (press conference start); at 14:50, if the move is >= 3A, enter in its direction; stop = opposite extreme of
  14:30-14:50 (at least 2A), target 2R, exit 16:00 New York. 52 / 68 trades end at 16:00 (12 stops, 4 targets); longs +7.2R, shorts +9.2R.
- Controls: non-event days -0.43R / trade (14 trades); random direction 5 seeds -0.16 to +0.10R vs +0.24R; random entry (Exness M1 2019 ->, 200 copies) p 0.005;
  long hold over the same minutes -0.09R / trade.
- Without the 5 best releases +6.7R. 2x costs +11.9R, 3x +7.5R (break-even cost multiple 4.7). Monte Carlo resample red 1.5%, randomize 0%; drawdown not clumped (58.6%).
- Sensitivities: decision at 14:40 +22.1R PF 2.12 (59 trades); latency 3 s +15.5R; extra slippage 0.5A +13.6R.
- Spread check: at the 2026 entries Dukascopy spread $0.60-1.16 vs Exness real ticks $0.11-0.22 (`SPREAD_CHECK_EXNESS.json`), so the replay is pessimistic on spread.

### Honest limits of S4
- Very few trades: 68 in 11 years (0.52 a month, about 6 a year). One year of 6 trades is red in 27% of Monte Carlo paths.
- Development 2016-2023 is weak (+4.7R from 45 trades, PF 1.38); most of the profit is 2024-2026 (+11.1R from 22 trades), when gold trended strongly.
- OOS was not untouched (the old News Pulse study looked at 2025-26 releases; these rules did not use them). In-sample design choices (press
  conference, 14:50, 16:00) are round but still chosen by hand before testing.
- The stop is wide (median 20A, ~$10 / oz in 2024-26), so position size is small; 0.5% risk over 11 years = +7.3%.
- FTMO: the entry is 50 minutes after the 14:00 statement and outside the 2-minute window, so it is also allowed on funded accounts.
  In a 1-2 month challenge it will trade 0-2 times: it is an add-on, not a way to pass faster.

## Buy & hold (native, Exness XAUUSD, 1x notional, `BUY_HOLD.json`)
- 2019-01-01 -> 2023-12-05 (dev shortened by tester history): -7.0% (price +60.2%, swap -67.2%), DD 47.5%.
- Validation: +22.3% (price +30.8%, swap -8.5%), DD 10.0%. OOS: +32.1% (price +45.8%, swap -13.6%), DD 43.9%.
- S4 holds gold ~70 minutes about 6 times a year, so the long-hold control over the same minutes (-0.09R / trade) is the more relevant comparison.

## Audit
- First run found a bug: when a straddle order gapped past its attached target, the engine booked the exit at the target price (a loss).
  A real broker closes at the target or better. Fixed; that run is kept in `native-INVALID-tpgap/`.
- First buy & hold run failed (relative study path); kept in `native-INVALID-relpath/`.
- Two S4 trades checked tick by tick (FOMC 2026-10-28 long +0.48R time exit; 2019-10-30 short stopped 3 s after entry at the real ask).

## Next (needs owner confirmation)
- S1-S3: rejected. Do not re-tune them on these events.
- S4: survivor for stage 5 (optimisation + walk-forward + Monte Carlo) only if the owner confirms; with ~6 trades a year, any search can only
  test a handful of settings. A native MT5 version (Dukascopy custom symbol, as for Gotobi) would be the next evidence step before any build.

Files: `RULES.md`, `build_calendar.py`, `calendar.json`, `download.py`, `windows.json`, `data/MANIFEST.json`, `engine.py`, `study.py`, `RESULTS.json`,
`ledgers/`, `LONG_HOLD.json`, `SPREAD_CHECK_EXNESS.json`, `BUY_HOLD.json`, `report.py`, `BALANCE.png`.

## Addendum 1 - S5 straddle 10 s before the release + aggressive ATR trail (owner idea, rules frozen first in RULES.md Addendum 1)
Buy stop ask + 1A / sell stop bid - 1A at release -10 s, both sides, initial stop 2A, trail 1A behind the best price (moved with a 1 s modify delay), exit +15 min.
`trail.py`, `RESULTS_TRAIL.json`, `RESULTS_TRAIL_BESTCASE.json`.

| Version | Trades | /month | /day | Win % | PF | Net R | Avg R | Dev R | Val R | OOS R |
|---|---|---|---|---|---|---|---|---|---|---|
| S5 MAIN (real fills) | 539 | 4.12 | 0.189 | 26.0 | 0.49 | -372.6 | -0.691 | -179.5 | -91.4 | -101.6 |
| Offset 2A | 470 | 3.59 | 0.165 | 30.9 | 0.56 | -259.9 | -0.553 | | | |
| Trail 2A | 539 | 4.12 | 0.189 | 26.5 | 0.53 | -369.0 | -0.685 | | | |
| Trail after +1R | 539 | 4.12 | 0.189 | 33.4 | 0.66 | -340.2 | -0.631 | | | |
| OCO | 342 | 2.61 | 0.120 | 24.3 | 0.44 | -277.2 | -0.811 | | | |
| No trail (static stop) | 539 | 4.12 | 0.189 | 19.1 | 0.66 | -396.0 | -0.735 | | | |
| Latency 3 s | 538 | 4.11 | 0.189 | 26.6 | 0.52 | -380.1 | -0.707 | | | |
| Extra slippage 0.5A | 539 | 4.12 | 0.189 | 20.0 | 0.31 | -642.1 | -1.191 | | | |
| BEST CASE: fill at the triggering quote (0 s broker delay) | 539 | 4.12 | 0.189 | 29.1 | 0.72 | -165.7 | -0.307 | -61.6 | -21.5 | -82.6 |
| ILLUSION: fills exactly at the order / stop price | 539 | 4.12 | 0.189 | 40.8 | 2.93 | +543.9 | +1.009 | | | |

- REJECTED: every version loses in every period and every event type (NFP -112.7R, CPI -125.2R, FOMC -134.7R); $10k at 0.5% -> $1,625.
- The trail helps a little (static -396R -> -373R) but cannot fix the entry: average entry slippage 1.21R (median 0.27R, 10% of trades > 4.15R),
  stop slippage 0.70R, spread + commission 1.06R per trade. Both sides fill on 197 of 342 releases (pre-release jitter fills one side, the jump stops it).
- Example NFP 2026-12-04: quotes go 3647.98 -> 3660.83 between 1.33 s and 1.74 s with no price in between. The buy stop at 3642.57 filled at 3660.83
  (+4.8R slippage), the early-filled sell was stopped at 3660.83 instead of 3641.85 (-6.2R). Filled at the levels, the same event would be +6.6R.
- Conclusion: the profit of a news straddle exists only if orders fill at their price; with real quotes the jump is skipped. A faster trail or a
  better ATR stop does not change this. Do not build it.

## Addendum 2 - the same straddles on Ava CME gold futures (owner: "if we do it on futures it will be better? try it on Ava MT5")
- Data: Ava real ticks of GCEc1 (CME gold continuous), read-only export from the ISOLATED Ava copy (`futures/export.py`, Common\Files\CalyxAvaGC,
  `futures/MANIFEST_AVA.json`). Ava keeps gold ticks only from 2024-03: 84 releases, of which 28 fall in delivery months, when the continuous symbol
  still points at the expiring contract (no trades, $2 spread); a trader would be in the next contract, whose old ticks Ava does not keep. Used: the
  56 releases with real trading (NFP 21, CPI 19, FOMC 16), 2024-03 -> 2026-12. Clock checked: the biggest 1-second trade burst is at +1 s.
- Ava execution: chart mode LAST, exchange execution -> pending stops and stop losses trigger on TRADES; fill at the next bid / ask, never better than
  the level. Micro Gold commission $2 / contract round trip ($0.20 / oz). Same rules as S1 / S5 / S4. CFD = Dukascopy on the same 56 releases.
  `futures/fut.py`, `futures/RESULTS_FUT.json`, `futures/RESULTS_FUT_DELAY.json`.

| Case (56 releases, 2024-03 -> 2026-12) | Trades | /month | /day | Win % | PF | Net R | Avg R |
|---|---|---|---|---|---|---|---|
| CFD S1 straddle -60 s | 82 | 2.47 | 0.11 | 22.0 | 0.21 | -116.5 | -1.421 |
| FUTURES S1 straddle -60 s | 72 | 2.17 | 0.10 | 26.4 | 0.16 | -128.1 | -1.780 |
| CFD S5 straddle -10 s + trail | 95 | 2.87 | 0.13 | 22.1 | 0.33 | -98.6 | -1.038 |
| FUTURES S5 straddle -10 s + trail | 76 | 2.29 | 0.10 | 35.5 | 0.48 | -66.9 | -0.881 |
| FUTURES S5, fill at the trigger quote (0 ms) | 76 | 2.29 | 0.10 | 44.7 | 1.68 | +44.0 | +0.579 |
| FUTURES S5, 25 ms | 76 | 2.29 | 0.10 | 38.2 | 0.71 | -33.1 | -0.435 |
| FUTURES S5, 50 / 100 ms | 76 | 2.29 | 0.10 | 34.2 | 0.66 / 0.55 | -40.1 / -56.8 | |
| CFD S5, 0 ms | 95 | 2.87 | 0.13 | 22.1 | 0.46 | -65.7 | -0.692 |
| FUTURES S5, levels filled exactly (illusion) | 76 | 2.29 | 0.10 | 55.3 | 5.02 | +120.0 | +1.579 |
| FUTURES S1, 0 ms | 72 | 2.17 | 0.10 | 44.4 | 0.93 | -4.3 | -0.060 |
| FUTURES S4 press conference | 15 | 0.45 | 0.02 | 73.3 | 5.36 | +9.3 | +0.620 |
| CFD S4 press conference | 15 | 0.45 | 0.02 | 80.0 | 5.73 | +10.0 | +0.668 |

- Futures ARE better for the trailing straddle (the market trades through the jump instead of the CFD quote skipping it): -0.88R vs -1.04R per trade.
- But it is positive ONLY if every stop fills at the exact quote of the triggering trade (0 ms). At 25 ms it is already -33R. And the 0 ms profit
  (+44R) comes from 5 releases: without them +1.1R. 76 trades, 2.75 years only. The 0 ms case is also a data-resolution case (the MT5 feed is a snapshot).
- Unknown and decisive: whether Ava holds the stop at CME as a native exchange order or triggers it on its MT5 server, and how much a market order
  slips through a thin release book. Only a live DEMO execution measurement can answer it (needs the owner's authorisation; nothing was placed).
- S4 behaves the same on futures (+9.3R / 15 trades vs +10.0R on CFD): it does not depend on release-second fills.
- Data cleaning: Ava's snapshot feed has 1,185 zero / crossed quotes in these windows; the last valid bid / ask is carried forward (trades kept).
  The first run without this is kept in `futures/INVALID-badquotes/` (main S5 -60.2R there).
- Verdict: REJECTED as a bot (fragile, few releases). Nothing built, installed or traded. The live Ava and normal MT5 terminals were not touched.
