# XAU News Rebuild - RAW rules (frozen 2026-12-09, before any result)

Owner request 2026-12-09: "exploit the news allowed during challenge ... news bots feel super over fitted ... focus only on XAUUSD ... NFP, CPI and FOMC only ... re-create these bots in a better way and make them more realistic".
Owner choices: Dukascopy real-tick download approved; test all four styles; stop after the raw results; the pipeline runs only after the owner confirms.

## Why a rebuild (what was wrong with the old bots)
- News Pulse XAU / XAG / BTC / EURUSD: separate lead time, offset, stop, trail and target PER EVENT TYPE, fitted on about one year (about 12 releases per type).
  The 2026-09-19 study: full-year fitted set +262%; earlier-period-selected set only +5.7% on the later months (current set +19.3%).
- The tester used generated ticks before 2026-01-01; no real spread widening or slippage at the release second (BTC / EURUSD single trades +86R / +110R).

## Design principles of the rebuild
1. ONE rule set per style, the SAME for NFP, CPI and FOMC. No per-event parameters.
2. Distances scale with volatility, never fixed dollars: **A = mean M1 true range (bid) of the 120 minutes before the release** (release -120 min to release -1 min).
   Gold went from ~$1,100 (2016) to ~$4,000 (2026); A follows it.
3. Round numbers only (1, 2, 3 x A; 2R targets). Nothing searched. Sensitivities are declared below and are diagnostics, not selection.
4. Real data, realistic execution (below). About 347 releases over 11 years instead of about 35.

## Data
- Calendar: `calendar.json` (`build_calendar.py`), 347 releases 2016-01-08 -> 2026-12-04: NFP 08:30 New York, CPI 08:30 New York, FOMC statement 14:00 New York;
  FOMC press conference flag (14:30 New York) per meeting. Sources: official BLS schedule / release archives and Federal Reserve FOMC pages (URLs per event).
  2020-01 -> 2026-10-02 copied from the 2026-10-08 US100 study calendar; 2016-2019 and Oct-Dec 2026 added 2026-12-09 from the official archive pages.
  ASSUMPTION: the archive pages show no time; 2016-2019 / late-2026 BLS = 08:30 ET, FOMC = 14:00 ET (standard schedule). Unscheduled Fed actions excluded
  (2019-10-04 call, 2020-03 emergency cuts). 2026-12-09 FOMC excluded (after the tick data end).
- Prices: Dukascopy XAUUSD real ticks (bid / ask, ms, UTC), dukascopy-node 1.52.0, window release -2 h .. +3 h. Stored in MT5 Common\Files\CalyxDukaXAU, hashes in data/MANIFEST.json.
- Non-event control windows: same weekday and clock time 7 days earlier (else +7, -14, +14, -21, +21 days), never within one day of any release, first candidate with >= 5,000 ticks.
- Dukascopy is an ECN feed, not FTMO. FTMO real XAUUSD ticks (read-only export, 2026-09-21 ->) are used only as a spread / fill diagnostic on the few overlapping releases.

## Execution model (all styles)
- Python tick replay (evidence type: replay on real ticks, not native MT5). Buys fill at ASK, sells at BID; exits on the opposite side.
- Latency: an order decided at time T reaches the market at T + 1.0 s (base). Market orders fill at the first tick at or after that time.
- Resting stop orders (straddle) and stop losses: triggered by the first tick through the level; fill at the first tick >= trigger + 0.25 s, never better than the level
  (models the broker execution queue at the release; slippage comes from the real tick path).
- Limit orders (pullback): fill at the limit price when the ask (buy) / bid (sell) trades at or through it by at least one tick (0.01).
- Targets are limit orders: filled at the target price on the first touch.
- Commission: FTMO measured $3 per lot per side = $0.03 per ounce per side ($0.06 round trip) in price units.
- No weekend or overnight holding (all exits within 3 h of the release). No swap.
- 1R = PLANNED stop distance. Market entries (S2, S4): fill price to stop. Pending orders (S1 stop orders, S3 limit): order level to stop, because the lots are fixed
  when the order is placed; slippage past the level therefore makes a loss larger than 1R (realistic). S1 target is set from the order level (TP attached to the pending order). Results in net R (after spread, slippage and commission).
  Money view: $10,000, 0.5% of balance per trade (each straddle side is its own trade), lots rounded DOWN to 0.01 (skip below 0.01).

## Styles (frozen)

### S1 STRADDLE - pre-release breakout orders
- At release -60 s: BUY STOP at ask + 2A, SELL STOP at bid - 2A (A as above). Both sides allowed (not OCO; owner's earlier decision).
- Stop loss 2A from the order level. Target 2R. Unfilled orders cancelled at release +120 s.
- Time exit: release +15 min.
- Max loss can exceed 1R on gaps: reported.

### S2 BREAKOUT - first release candle
- Anchor P0 = bid close of the M1 bar before the release (release -60 s .. -1 ms).
- At release +60 s (close of the first release M1 bar): move m = bid close - P0. If |m| >= 3A, enter in the direction of m at market (with latency).
- Stop = midpoint of the first release bar (its high / low midpoint), but at least 2A from the fill. Target 2R.
- Time exit: release +30 min. No entry if the spread at decision time > 0.5 x stop distance.

### S3 PULLBACK - continuation after the first 5 minutes
- Impulse: from P0 to the extreme reached (bid) in release .. release +5 min, in the direction of the release +5 min bid close vs P0. Requires |close(+5 min) - P0| >= 4A.
- At release +5 min: LIMIT order at the 50% retracement of the impulse (P0 -> extreme). Stop = P0 -/+ 0.5A (beyond the anchor). Target 2R.
- Limit valid until release +30 min; time exit release +60 min.

### S4 PRESSER - FOMC press conference (FOMC meetings with a press conference only)
- Anchor Q0 = bid at 14:30:00 New York. At 14:50 New York: move q = bid - Q0. If |q| >= 3A (same pre-statement A), enter in the direction of q at market.
- Stop = the opposite extreme of 14:30-14:50 (bid), but at least 2A from the fill. Target 2R. Time exit 16:00 New York.

One trade per style per release (S1: one per side). No re-entry, trail, break-even, grid or martingale. Styles are tested separately (independent accounts).

## Sensitivities (declared now; diagnostics only, never used to pick)
- S1: offset 1A / 3A; OCO version (second order cancelled when the first fills) as diagnostic.
- S2: M5 first bar (decision at +5 min, threshold 4A).
- S3: 38.2% retracement.
- S4: decision at 14:40 New York.
- Execution stress: latency 3 s; extra slippage +0.5A on every stop fill and market entry.

## Splits (data_split.py, history start 2016-01-08, end-exclusive 2026-12-05)
- Development 2016-01-08 -> 2023-12-05, validation 2023-12-05 -> 2024-12-05, final OOS 2024-12-05 -> 2026-12-05.
- OOS is NOT untouched: the old News Pulse bots were fitted on 2025-09 -> 2026-09 releases and those results were inspected earlier. These raw rules were written without using them.

## Controls
- NON-EVENT days: same rules on the control windows (frequency and mean R).
- RANDOM DIRECTION: same entries / stops / targets with the side flipped by a seeded coin (seed 20261209), 5 seeds.
- RANDOM ENTRY (pipeline robustness.random_entry_control, 200 copies, seed 20261111) on Exness XAUUSD M1 bars (2019-01 ->), same clock time / stop / target / hold.
- Event-window LONG hold (buy at release, exit at the same time as each trade) and the required native buy & hold benchmark (buy_hold.run, cache allowed).

## RAW gate (all must hold, per style)
- At least 60 trades; total net R > 0 and PF >= 1.15.
- Net R > 0 in development, validation and OOS.
- Without the 5 best releases still > 0.
- Mean R above the non-event control and above every random-direction seed mean; random-entry p <= 0.10.
- Total > 0 at 2x costs (spread + slippage + commission, robustness.cost_stress).
- Monte Carlo (robustness.three_monte_carlo): resample red <= 5% (full sample).
Survivors go to the full pipeline only after the owner confirms.

## Report
Per style and per event type: trades, trades/month, trades/day, win %, PF, net R, avg R, max DD (R), money view at 0.5%, dev / val / OOS, last 12 months, per year, balance graph.
Floating DD within trades is measured from the tick path. Nothing installed, no live account touched.

## Addendum 1 (2026-12-09, owner, frozen BEFORE any result of it): S5 STRADDLE 10 s + aggressive ATR trail
Owner: "place buy stop and sell stop 10s before the news event and trail it aggressively, use some kind of good ATR based stop".
Same data, calendar, splits, costs, controls and RAW gate as above. A = the same pre-release M1 ATR (120 min).
- At release -10 s: BUY STOP at ask + 1A, SELL STOP at bid - 1A. Both sides allowed (not OCO). Unfilled orders cancelled at release +120 s.
- Initial stop 2A from the order level (1R = 2A, lots fixed at placement). No fixed target.
- Trailing stop from the fill: stop = best price since the fill (bid for longs, ask for shorts) minus / plus 1A, only ever tightened.
  REALISM: an EA moves the stop with a modify request, so the trail uses the best price as of 1 s earlier (= latency); between modifies the old stop stands.
- Stop fills as before: first tick >= trigger + 0.25 s, never better than the stop. Time exit release +15 min.
Declared variants (diagnostics, not selection):
- T_OFF2: offset 2A. T_TRAIL2: trail distance 2A. T_BE1R: trail starts only after +1R (then 1A). T_OCO: other order cancelled on the first fill.
- T_STATIC: no trail (initial stop only, time exit +15 min): isolates what the trail adds.
- T_LEVELFILL: diagnostic of the tester illusion: fills exactly at the order level and stops exactly at the stop price.
- Stress: latency 3 s (orders and trail modifies), extra slippage +0.5A.
Random-direction control: same fill tick, side by seeded coin, same initial stop and trail. Random-entry control (bar-based) uses the initial stop,
no target and the real holding time (it cannot model the trail; reported as a weak control).
