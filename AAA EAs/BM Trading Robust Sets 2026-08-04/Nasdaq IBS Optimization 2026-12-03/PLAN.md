# Nasdaq IBS ("Riptide" tighter version) optimisation: stage 5 + 6 (frozen 2026-12-03, before any engine or search result)

Owner 2026-12-03: "optimise the tighter version with the full pipeline". Raw study: `Nasdaq IBS Riptide Raw 2026-12-03/` (MAIN 0.2 / 0.8 failed the raw gate
on validation; T10 0.1 / 0.9 was a post-hoc sensitivity: all +193% PF 2.63). The search starts from T10 as the base. DISCLOSED: T10 was picked after
viewing all years, including validation and OOS; the raw gate was failed by MAIN. This is an owner-authorised exploratory continuation.

## Data split (data_split.research_split('2019-07-16', '2026-11-28'); USTEC data start 2019-07-16)
- Development 2019-07-16 -> 2023-11-28: search, plateau, ranking.
- Validation 2023-11-28 -> 2024-11-28: ranks the finalists (top 3 + plateau), picks ONE.
- OOS 2024-11-28 -> 2026-11-28: the frozen pick runs ONCE. Label: RETROSPECTIVE, PREVIOUSLY INSPECTED (the raw study reported these years for T10).
- Walk-forward: robustness.rolling_folds (3 y train / 1 y test) inside 2019-07-16 -> 2024-11-28, walk_forward over every evaluated config with its
  one-step neighbours, 2,000 blind runs; gate chained test total > 0 and p <= 0.10.

## Engine and parity
- Numba replay on Exness USTEC M1 bid bars + bar spread (`bars/USTEC_m1.npy`, read-only export of the isolated tester, 2019-07-16 -> 2026-11-27).
  NY clock with US DST (server = UTC). Decision price = open of the M1 bar at the decision minute (bid); session high / low from the M1 bars before it + that price.
  Entry at ask (bid + bar spread), exit at bid. Stop (when used) checked on every later M1 bar (bid low), filled at the stop or the bar open if gapped.
- Size 1x notional of equity at entry (raw rule, not a search dimension). Trade return = (exit - ask - commission - swap) / ask, compounding;
  R = 100 x return (% of balance, same unit as the raw study). Costs from the raw native ledgers: commission $0.625 per lot round trip,
  swap -$6.204 per lot per calendar night (fixed per lot, weekends included).
- Daily data (causal): RTH daily close = last bar before 16:00 NY; D1 ATR14 = SMA of RTH true range; SMA50 / SMA200 of RTH closes; previous RTH high / close.
- Parity before any search: engine vs native raw MAIN, T10, T30 (all period): same entry day on >= 95% of native trades and total R within 15% (or 10 R).
  If it fails, the search does not start (fix recorded as an addendum first).
- Native MT5 confirms the pick: EA v1.10 with new inputs whose defaults reproduce v1.00 (default parity vs raw T10 required), Model 4, headless.

## Search (staged, top 3 carried per stage, every configuration counted)
| Stage | Dimension | Values |
|---|---|---|
| 1 | Entry / exit thresholds | entry 0.05, 0.10 (base), 0.15, 0.20, 0.25, 0.30 x exit 0.60, 0.70, 0.80, 0.90 (base), 0.95 |
| 2 | Decision time NY | 15:00, 15:30, 15:45, 15:55 (base) |
| 3 | Day range | RTH 09:30 -> now (base); full CFD day 18:00 NY previous evening -> now |
| 4 | Extra exit | none (base); price > previous RTH high; price > entry price (first profitable decision) |
| 5 | Max hold (trading days) | none (base), 2, 3, 5, 10 |
| 6 | Stop | none (base); 1, 2, 3, 4 x D1 ATR14 below the entry |
| 7 | Trend filter | none (base); above SMA200; above SMA50; below SMA200 |
| 8 | Entry filter | none (base); down day (price < previous RTH close); day range >= 1 ATR; day range <= 1 ATR; two lower closes in a row |
| 9 | Weekday | all (base); no Friday entries; no Monday entries |

- Score: mean of the development PF rank and R / closed-DD rank; minimum 60 development trades (~1.1 a month); development total > 0. Never return alone.
- Plateau: each finalist's one-step neighbours (every dimension, one value either side): >= 70% profitable in development, neighbour median PF >= 1.05.
- Validation pick: best validation R / DD among plateau finalists with validation total > 0 and PF >= 1.10. If none: REJECTED_AT_VALIDATION
  (raw T10 also shown on validation for reference, not as a candidate).
- OOS (once): pick > 0 and PF >= 1.10; side by side with T10 and MAIN on every window and year.

## Stage 6 (native Model 4 ledger of the pick, 2019-07-16 -> 2026-11-28, + 6m / 1y / 3y / 5y windows)
Three-way MC (1,000 runs, seed 20261104, full + one-year horizon), cost stress 1x / 2x / 3x, best-day dependence, deflated Sharpe with the configuration
count, buy & hold (raw study runs). Random-entry control (declared adaptation: this system has no fixed stop / target): 200 engine copies that enter at the
same decision time on random flat days with probability = the pick's entry rate, same exit / stop / hold rules; p = share of copies with mean R >= real,
per dev / val / OOS; gate p <= 0.10. If the pick fails validation, OOS or MC it is reported as rejected.
Every results table: trades, trades / month, trades / day. Nothing is installed or deployed by this study.
