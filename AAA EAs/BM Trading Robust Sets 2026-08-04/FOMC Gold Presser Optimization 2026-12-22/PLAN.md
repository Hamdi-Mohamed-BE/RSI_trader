# FOMC Gold Presser (S4) optimisation, stage 5 + 6 - frozen 2026-12-22, before any search result

Owner 2026-12-22: "go with F4 FOMC gold" (RESEARCH PLAN F4: S4 FOMC press conference -> full pipeline, then native MT5).
Raw study: `XAU News Rebuild Raw 2026-12-09/` (S4: anchor bid 14:30 NY, at 14:50 enter with the move if >= 3A, stop opposite 14:30-14:50 extreme
(>= 2A), target 2R, exit 16:00 NY; 68 trades 2016-26 +16.4R PF 1.94). Already seen: the raw results by year, and the 14:40 sensitivity (+22.1R).

## Data and engine
- Dukascopy real XAUUSD ticks (release -2 h .. +3 h windows, `Common\Files\CalyxDukaXAU`), the frozen raw engine helpers (1 s latency, stop fills
  0.25 s after the trigger never better than the level, $3 / lot / side, A = mean M1 true range 14:00-2h .. 14:00-1min). FOMC meetings WITH a press
  conference only. Owner rule: from 2020-01-01. Parity: the new engine with raw settings must reproduce the raw S4 ledger (2020 ->) trade for trade.

## Split (data_split.py, 2020-01-01 -> 2026-12-05 exclusive = data end)
- Development 2020-01-01 -> 2023-12-05 (search + plateau), validation 2023-12-05 -> 2024-12-05 (pick 1 of the top 3), OOS 2024-12-05 -> 2026-12-05
  (evaluated once; PREVIOUSLY INSPECTED in the raw study). About 8 meetings a year: development ~31, validation 8, OOS ~16 -> very small samples.

## Search (full grid, every configuration counted in SEARCH_RESULTS.json)
| Dimension | Values (raw in bold) |
|---|---|
| Decision minute after 14:00 NY | 40, 45, **50**, 55, 60 |
| Threshold \|move since 14:30\| | 2, **3**, 4, 5 A |
| Stop | **opposite 14:30-decision extreme, >= 2A**; fixed 3A; fixed 5A |
| Target | 1, 1.5, **2**, 3 R; none (time exit only) |
| Time exit after 14:00 NY | 90, **120**, 150 min |
| Breakeven at +1R | **off**, on |
| Direction | **both**, long only, short only |

## Selection (frozen)
1. Eligible in development: >= 15 trades, net R > 0, PF >= 1.15.
2. Plateau: >= 70% of one-step neighbours (each dimension one value either side) have development net R > 0.
3. Rank eligible plateau configs by plateau score = mean development t-value of the config and its neighbours; top 3 go to validation.
4. Pick = the finalist with the best validation R / DD among those with validation R > 0; it must ALSO beat the raw rules' validation R / DD,
   else verdict NO_IMPROVEMENT (keep raw).
5. Stage 6 on the pick (and on raw for comparison): OOS once; three-way Monte Carlo (resample red <= 5%, randomize red <= 10%); random-entry control
   (Exness XAUUSD M1 2020 ->, 200 copies, p <= 0.10); cost stress 2x > 0; walk-forward 3 y / 1 y inside 2020-01-01 -> 2024-12-05 (only 2 folds;
   min trades lowered to 12 per train window because 3 years hold ~24 meetings; disclosed), 2,000 blind runs, p <= 0.10.
6. Native MT5 (existing `FOMC Gold Presser EA 2026-12-15`, inputs threshold / min stop / target / decision / exit) confirms the pick if it is
   expressible with inputs; otherwise an EA change is needed first (reported, not done without the owner).
Results in R first; trades, trades / month and trades / day in every table.
