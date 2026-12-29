# Calyx EA pipeline — canonical definition

Amended **2026-12-28 (user: "always test these options when I say run pipeline")**: every stage-5 optimisation always includes the
**mandatory exit-management grid** and **timing grid** (5.2a) and runs in **two passes** (5.3 step 0): pass A = entry / timing / structure
search with the simple exits, pass B = the full exit grid on the raw structure + the 20 best pass-A structures (dev only). A study that
cannot apply an item (e.g. no intraday data for an EMA trail) records why. Raw tests stay MAIN only (no grid).
Profile fit (FTMO profile sim, add / swap into Current 12 and Steady 12) runs ONLY for ideas the owner tagged GREEN or LIGHT GREEN, and
only after asking the owner each time.

Amended **2026-10-20 (user: "do them all", AI Trading Library review)**, added without changing earlier verdicts:
- **Best-day falsifier** in stage 4 and stage 6: `Calyx Research Pipeline/robustness.py` `dependence()`.
- **Bear review** before stage 5 and stage 7 decisions: the `/bear-review` project skill, run in a fresh session or subagent.
- **Kill switch and go-live checklist** in stage 9: `_Ops Monitor/` (kill_switch.py, go_live.py).
- **Weekly live debrief** and **monthly EA review** while EAs run on demo: `_Ops Monitor/` (fetch_live.py, debrief_backtest.py, live_debrief.py).

Amended **2026-11-04 (user)**: stage 6 now has the **three-way Monte Carlo**: reshuffle, resample and randomize
(`robustness.three_monte_carlo`).

Amended **2026-11-05 (user)**: every **new EA idea** is always compared to **just buying and holding** the same asset (stage 3, 4 and 6;
`Calyx Research Pipeline/buy_hold.py`). Older EAs are not compared yet; the owner will revisit them separately.

Amended **2026-11-11 (user: "add point 4 to the pipeline", ideas from the QuantLab research library)**, three stricter checks in
`Calyx Research Pipeline/robustness.py` (policy keys `random_entry_control`, `cost_stress`, `walk_forward`):
- **Random-entry control** (stage 4 and 6): 200 copies of the strategy's own trades on random days, same direction, clock time, stop, target,
  holding time and cost; p ≤ 0.10 to pass the raw gate. Keeps the old random-direction controls too.
- **Cost stress** (stage 4 and 6): results at 1×, 2× and 3× the recorded costs; the total must stay positive at 2×.
- **Rolling walk-forward with blind runs** (stage 5): 3-year train / 1-year test folds inside the pre-OOS history, plateau selection,
  2,000 blind runs on scrambled training scores; chained test total > 0 and p ≤ 0.10 against the blind runs. The fixed last-two-year OOS still
  decides once afterwards.

Amended **2026-10-06 (user): final out-of-sample (OOS) is always the last TWO calendar years**
ending at the frozen study end-exclusive date (normally through yesterday, UTC). All development and finalist
selection must finish before that two-year window. Never shorten it to 6/12 months because data or trades are scarce.
Shared date planner: `AAA EAs/Calyx Research Pipeline/data_split.py`.

Amended 2026-09-26 at the user's instruction: stage 5 (optimization) is a **full parameter search** over every dimension
we can think of — timeframe, entry model, exit model, stop type (static vs trailing variants), risk:reward 0.5–6R,
trading session (Asia / London / New York / London–NY overlap / all), direction, filters and trade management — and the
**best version must then go through Monte Carlo simulation** before promotion.

This file supersedes the short list in `CLAUDE_CODE_ONBOARDING.md` §9 where they differ. Thresholds live in
`AAA EAs/Calyx Research Pipeline/pipeline-policy.json`; the stage-5 search space lives in `OPTIMIZATION SEARCH SPACE.json`
(next to this file). Existing tools are reused: study runners (`run_*.py` pattern: isolated tester, report/input
checks, port-3000 wait, gzip evidence), `calyx_pipeline.py` (bootstrap, deflated Sharpe, cost stress), and the FTMO
simulators in `FTMO Portfolio Pass Simulation 2026-09-24/`.

Standing rules for every stage: isolated tester `_Backtests/MT5-DMC-20260811` only (never the live terminal or Ava),
one tester at a time, rules/gates written before results, every tried configuration counted, native MT5 / ledger
overlay / Monte Carlo reported as different evidence types, every results table shows trades, trades per month and per
trading day, return, PF, win rate, max equity DD and win/loss streaks.

---

## Stage 1 — Rules first
Extract explicit rules from the source (video, paper, user idea). Fill gaps with stated defaults marked "(ours)".
Choose a **control** (same trade without the signal: random entries, any candle, random symbols) and the **gate**.
Freeze in `run-config.json` before any test.

## Stage 2 — Research EA
Build in a dated research folder with the shared sizing helpers (1% risk, lots rounded up). Compile 0 errors /
0 warnings; smoke test one short window and read the trades. Improvements to live EAs are added as **default-off
switches** and must pass **parity** (switches off = production, trade for trade).

## Stage 3 — Raw native test (no tuning)
6m / 1y / 3y / 5y windows (website windows). Fast screen = Model 1 on 3y/5y; confirmation = Model 4 real ticks with
150 ms delay and broker costs on every period. The runner checks EA/symbol/dates/inputs in each report and journal flags.
**Buy-and-hold benchmark (mandatory for every new idea, added 2026-11-05):** run `buy_hold.run(study, symbol, windows)` on the same asset, windows
and deposit: `Benchmarks/Calyx Buy Hold Benchmark EA` buys once at 1x notional and holds, native Model 4, with real spread, commission and swap. Every results
table shows beside the strategy: buy-and-hold return, its price return before financing, its swap cost, its equity drawdown (MT5 relative), and the
`buy_hold.compare` verdict. For a multi-asset idea, show each asset. On an FX pair, long is an arbitrary direction: say so.

## Stage 4 — Raw gate
Positive and PF ≥ 1.15 on 3y and 5y, ≥ 30 trades, better than the control. **FAIL → stop** (no optimizing a loser).
Report the buy-and-hold comparison on 3y and 5y next to the gate. It is a **required comparison, not an automatic reject**: compare return AND return / drawdown, because
a strategy can lag on return and still be worth having at far less risk, while a higher return at a much bigger drawdown is not a clean win. State plainly when the idea lags on both,
and the owner decides.
PASS or near-miss with a clear reason → report and ask the user whether to run stage 5.
**Added 2026-10-20 — best-day falsifier.** Every report shows the 3y/5y totals without the best day, without the best trade, without the 5 best days, and without the worst day. A positive total that turns ≤ 0 without the single best day or best trade **fails** the gate (`robustness.dependence()`); the 5-best-days and worst-day figures are diagnostics.
**Added 2026-11-11 — random-entry control and cost stress.** `robustness.random_entry_control(trades, bars)` (200 copies, seed 20261111):
each copy keeps every trade's direction, clock time, stop, target and holding time and enters on a random day of the same price history; the
raw gate needs **p ≤ 0.10** (screens out market drift; it does not prove an edge). `robustness.cost_stress(results, costs)`: the 5y total must
stay **> 0 at 2× the recorded costs** (spread + commission + swap in R); 3× and the break-even multiple are reported.
Before asking about stage 5, run a **Bear review** of the test design (`/bear-review`, fresh context) and put its unanswered points in the report.

---

## Stage 5 — Optimization (full parameter search) — needs user approval

Goal: find the best settings for the strategy, choosing a **stable plateau**, not the single highest backtest.

### 5.1 Data split (fixed before searching)
- **Final OOS / holdout: last TWO calendar years**, `[study_end - 2 calendar years, study_end)`. Freeze the
  exact end date before searching; use a calendar anniversary, not 730 trading/calendar days. The default end date
  is start of today UTC (through yesterday). Data freshness/coverage is checked against this requested window;
  a stale broker feed does not silently move the end date backwards. An explicitly requested historical study may
  use its stated historical end date.
- **Validation**: the 12 months immediately BEFORE OOS; use only this older period to rank finalists.
- **Development**: the available history BEFORE validation; all parameter searches/plateau checks occur here.
  Training/validation and OOS must be chronological and non-overlapping. A five-year history therefore splits into
  two development years, one validation year, two final OOS years. Use more older history if necessary.
- Example for a study ending **2026-10-06 exclusive**: OOS **2024-10-06 → 2026-10-06**; validation
  **2023-10-06 → 2024-10-06**; development ends **2023-10-06**.
- Evaluate the final frozen candidate **once** on the two-year OOS. If it fails, reject it; no re-tuning or choosing
  a different finalist using OOS results. Last-year/6m/3m tables are diagnostic subwindows of this OOS, not selection
  windows. Any additional unused earlier history is a separate stress test, not a replacement for the two-year OOS.
- If coverage or the older development/validation sample is insufficient, report **insufficient evidence**;
  obtain more data or stop. Do not relax sample gates or shrink OOS to manufacture a pass.
- Prior raw tests/reviews may already have exposed the last two years. Keep the same required dates but label the
  final check **retrospective OOS, previously inspected**, not genuinely untouched. Preserve dated historical
  reports/protocols; do not retroactively relabel their shorter holdouts as compliant two-year results. In-flight
  studies using old dates require a new frozen split/revision, not silently overwritten evidence.
- Record all three boundaries and selection provenance in `data-split.json` / `run-config.json`. Warm-up bars and
  rolling indicators may use causal past observations; fitted parameters/thresholds must not use future OOS data.

### 5.2 Search dimensions (see `OPTIMIZATION SEARCH SPACE.json` for exact values)
| Dimension | What is compared |
|---|---|
| Timeframe | M1, M3, M5, M15, M30, H1, H4, D1 (whichever the logic allows) |
| Entry model | market on signal close, next-bar open, limit retest (fixed/ATR offset), stop-entry breakout, confirmation candle |
| Stop type | static: fixed price/points, ATR multiple, % of price, signal-candle / swing extreme, range/structure level |
| Stop management | none, breakeven at X R, **trailing**: ATR trail, % trail, MA trail, swing/structure trail, chandelier, step/lock (e.g. dynamic 50-20) |
| Take profit / exit | fixed R **0.5, 0.75, 1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6**, no target + trail, next level, time exit, end of session/day, partial close (e.g. 50% at 1R + trail) |
| Session | Asia, London, New York, London–NY overlap, NY open only, all hours; plus day-of-week exclusions |
| Direction | long only, short only, both |
| Filters | trend (EMA/SMA slope, higher-timeframe bias), ADX strength, DI agreement, volatility regime (ATR percentile), news blackout, spread cap |
| Trade management | max trades/day, one position vs pyramiding, re-entry after stop, max holding time, flat at session end vs hold overnight/weekend |
| Symbols | the requested assets + transfer to related ones (e.g. XAU/XAG, USTEC/US500/US30, BTC/ETH) |
| Risk model | fixed 1%, reduced risk, adaptive portfolio controls (reported separately; risk never "optimizes" the edge) |

### 5.2a Mandatory exit-management and timing grid (2026-12-28, always run)
| Item | Values always tested |
|---|---|
| Initial stop | none (if the raw rule has none), **% of price** 0.25 / 0.5 / 1 / 1.5 / 2, **ATR** 0.5 / 1 / 1.5 / 2 / 3 x (daily ATR and the signal timeframe's ATR), structure / range level when the logic has one |
| Fixed target | none, **0.5, 0.75, 1, 1.5, 2, 3, 4, 6 R** |
| Break-even | no, stop to entry at +0.5R / +1R |
| Trailing type | none; **R-based** 0.5 / 1 / 1.5 stop distances behind the best price; **daily-ATR** 0.25 / 0.5 / 1 x behind the best price; **intraday ATR chandelier** (M15 ATR14 or the signal TF) 1 / 2 / 3 x; **EMA trail** (stop at the EMA when it is on the profit side) M5 20 / 50, M15 20 / 50, H1 20 / 50, EMA120 on the signal TF |
| Trailing start | from entry, after +0.5R, after +1R |
| Timing | entry time / session start, exit time / time stop (at least 4 entry and 4 exit times around the raw ones), weekdays (all / no Monday / no Friday), flat at session end vs hold |
| Direction | both, long only, short only |
Indicator values always come from the last CLOSED bar (no look-ahead); a bar touching stop and target counts as the stop.

### 5.3 Search procedure
0. **Two passes (2026-12-28).** Pass A: timing / entry / direction / filters with simple exits (stop types, a few targets, one trail).
   Pass B: the full 5.2a exit grid on the raw structure + the 20 best pass-A structures by development R/DD. One selection over pass B
   (plateau neighbours = one step in any exit item or a neighbouring structure), then validation, walk-forward, OOS once, Monte Carlo, native.
1. **Staged search** (default, matches `pipeline-policy.json` one-factor-at-a-time): timeframe → entry model → stop
   type → stop management (static vs trailing variants) → RR / exit → session → direction → filters → management.
   Keep the top 3 at each stage; carry them forward.
2. **Joint neighbourhood check** around the finalists (small grid over the 2–3 most sensitive parameters) to confirm a
   plateau: neighbours must stay profitable; a lone spike is rejected.
3. Rank on development PF and return/drawdown, with minimum trade counts; never on return alone.
4. **Count every configuration tried** (for the deflated Sharpe) and keep every result in `SEARCH RESULTS.json`.
5. Older pre-OOS validation picks one final version; the **last-two-year OOS** confirms it **once**.
6. **Rolling walk-forward with blind runs (added 2026-11-11).** Inside development + validation only: `robustness.rolling_folds` (3-year train,
   1-year test) and `robustness.walk_forward(ledgers, neighbours, folds)`: each fold picks the best plateau (setting + one-step neighbours,
   ≥ 30 training trades), trades it on the next year, and only test years are chained. 2,000 blind runs repeat the same selection on scrambled
   training scores. Gate: chained test total > 0 and **p ≤ 0.10** against the blind runs; report every fold's choice and result. A search
   that cannot beat its own blind runs found nothing, whatever its best single cell shows.

### 5.4 Stage-5 outputs
Side-by-side tables per dimension (e.g. trailing vs static stop, 0.5R…6R, Asia vs London vs NY vs overlap), the
plateau chart, the frozen final SET, holdout result, and the list of rejected alternatives.

---

## Stage 6 — Monte Carlo on the best version — mandatory before promotion
Run on the frozen final version's **native Model 4 trades** (development + validation + holdout):
- **Block bootstrap** (10,000 paths, block length 5 — policy): distribution of return, PF, max DD; require return p05 > 0
  and PF p05 > 1 (policy thresholds).
- **Three-way Monte Carlo** (amended 2026-11-04, owner request; `robustness.three_monte_carlo`, 1,000 runs, seed 20261104,
  per-trade results in R in close-time order; run on the full sample AND on one-year horizons; policy `three_way_monte_carlo`):
  1. **Reshuffle** (order luck): same trades, random order, so the total is fixed and only the pain changes. Report where the real
     drawdown and losing streak rank among the shuffles. If the real drawdown is worse than 95% of them, flag **CLUMPED LOSSES**
     (losses arrive together, not at random). Size and set kill switches from max(real drawdown, shuffled p95). Diagnostic, not a gate.
  2. **Resample** (trade luck): draw trades with replacement. Gate: at most **5%** of full-sample runs end ≤ 0.
  3. **Randomize** (the broker): drop each trade with 10% probability and charge every kept trade an extra cost drawn from
     [0, 2 × 0.05R], on top of the recorded costs. Gate: at most **10%** of full-sample runs end ≤ 0. Drop-only and cost-only runs are
     reported separately, so missed trades and costs are not mixed up. A cost ladder (0.02 / 0.05 / 0.10 / 0.20R) and the
     break-even extra cost are also reported. The 0.05R level is a declared assumption; replace it with the measured broker
     spread/slippage when available (never invent a "measured" cost).
- **Cost stress and random-entry control** on the frozen final version (2026-11-11): totals at 1× / 2× / 3× recorded costs (must stay > 0 at 2×)
  and the random-entry p-value on development, validation and OOS.
- **Prop-firm simulation** (FTMO rules): pass probability for phase 1/2, breach probability, days to pass, at the
  chosen risk — using the existing FTMO simulators; equity-path caveats stated.
- **Portfolio overlap**: correlation with and marginal effect on the current portfolio.
- **Buy-and-hold**: the frozen final version vs buy-and-hold on the development, validation and OOS windows and every calendar year.
Tool: `calyx_pipeline.py --tested-configurations <count from 5.3>` plus the FTMO simulators.

## Stage 7 — Production build (needs approval)
Production EA + SET, parity (production = research final), hashes; installer item behind a new BAT option first;
`-ValidateOnly` dry run on no terminal.

## Stage 8 — Website & portfolio evidence (needs approval)
Evidence cache for 6m/1y/3y/5y, new website mode/graph, portfolio rebuild + consistency audit, tests. The owner
restarts/redeploys the site.

## Stage 9 — Go live (user)
The user runs the BAT on MT5. Claude never attaches EAs, replaces SETs, restarts MT5 or trades. Update `CLAUDE.md` /
handoff with date, artifacts and limitations; push to GitHub only when asked.

**Added 2026-10-20 — before and after go-live:**
- **Kill-switch thresholds**: `_Ops Monitor/kill_switch.py`, from a day-block bootstrap of the frozen evidence. Written down before live trading.
  - WATCH = 95th percentile of the 3-month drawdown or losing streak.
  - KILL = the higher of the 99th percentile and the worst value seen in history.
- **Weekly debrief** on the demo: `fetch_live.py` (read-only), `debrief_backtest.py` (same week, isolated tester), `live_debrief.py`.
  - Execution is compared with the backtest, never the result.
  - The output is one proposed change per week; the owner decides.
- **Monthly EA review**: `go_live.py monthly` gives each EA KEEP, ENFORCE, QUESTION, WATCH, KILL or OFF-ROSTER.
- **Step-up checklist**: `go_live.py checklist`, six questions (mechanical, followed, logged, bounded, allowed, owned). All six must be YES before an EA moves from demo to real money or a funded account.
- **News EAs**: `_Ops Monitor/event_sheet.py` produces the official NFP/CPI/FOMC sheet with a count check and timezone lines, plus a live entry-timing audit.
