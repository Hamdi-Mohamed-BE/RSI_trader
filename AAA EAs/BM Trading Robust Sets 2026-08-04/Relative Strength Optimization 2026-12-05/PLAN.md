# Relative Strength optimisation, stage 5 + 6 (frozen 2026-12-05, before any search result)

Owner 2026-12-05: "do both" (add Relative Strength to Best 1-Step + run the full optimisation pipeline on it).
Raw study: `Relative Strength Raw 2026-12-05/` (REPORT.md). MAIN (USTEC vs US500 beta residual Z at 10:00 NY, Z 1.25, stop 0.6 / target 1.0 x
20-day avg RTH range, flat 15:58 NY) passed every raw gate: 990 trades +86.1R PF 1.26, dev / val / OOS +34.9 / +18.1 / +33.1R.
Only USTEC is traded (US500 is the reference series). No other asset is optimised.

## Data split (data_split.py, study end 2026-11-28 exclusive = tester data end)
- **Development:** 2019-07-16 -> 2023-11-28 (effective from 2019-12 after the lookback). All searches and plateau checks.
- **Validation:** 2023-11-28 -> 2024-11-28. Ranks the finalists (top 3 from development) and picks ONE.
- **OOS:** 2024-11-28 -> 2026-11-28 (last two calendar years). The frozen pick is evaluated ONCE.
  Label: RETROSPECTIVE, PREVIOUSLY INSPECTED (the raw study showed these years and the last two months).
- **Walk-forward (stage 5.6):** robustness.rolling_folds, 3 y train / 1 y test, inside 2019-07-16 -> 2024-11-28 only; 2,000 blind runs;
  gate p <= 0.10 and chained total > 0.

## Engine (search tool) and parity
- Python / numba replay on the read-only Exness M1 exports `Index IBS Frequency Raw 2026-12-03/bars/{USTEC,US500}_m1.npy` (bid OHLC + bar spread).
- Statistics exactly as the EA: clean RTH day (>= 380 bars, last bar >= 15:50, no early close), beta / residual sigma from per-day sums of matched
  consecutive 1-minute RTH log returns (minute > 09:30), avg RTH range of USTEC, anchor = last USTEC bar before 09:30 (US500 bar at or before it).
- Entry at the open of the bar after the check (ask for buys = bid + bar spread). Inside each M1 bar the stop is checked before target / trail
  (conservative). Flat at the open of the flat-time bar. Commission per lot from the native ledger (+ a fill-cost calibration if needed, disclosed).
- Parity before any search: engine MAIN vs the native Model 4 MAIN ledger. Gates: same entry day + direction on >= 95% of native trades;
  total R within 15% (or 10 R) of native. Also reported for Z15 and NOBETA.
- Native MT5 confirms the final version (Model 4; the EA gets default-off inputs only; defaults must reproduce v1.00 trade for trade).

## Search (staged, top 3 carried per stage, every configuration counted in SEARCH_RESULTS.json)

| Stage | Dimension | Values |
|---|---|---|
| 1 | Check time (minutes after the 09:30 open; Z uses sqrt(minutes)) | 15, 30, 45, 60, 90 |
| 2 | Signal | Z 0.75 / 1.0 / 1.25 / 1.5 / 1.75 / 2.0 / 2.5; beta OLS or beta fixed 1 |
| 3 | Lookback days (beta, sigma, avg range) | 10, 20, 40, 60 |
| 4 | Initial stop (x avg RTH range) | 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.25 |
| 5 | Stop management | none; breakeven at 0.5 / 1 R; range trail 0.25 / 0.5 / 0.75 x avg range from +0.5 / 1 / 1.5 R |
| 6 | Target | none (flat time); 0.5 / 0.75 / 1 / 1.25 / 1.5 / 1.67 (raw) / 2 / 2.5 / 3 / 4 / 5 / 6 R |
| 7 | Session | flat 12:00 / 14:00 / 15:58 NY; re-check every 30 min until 11:00 / 12:00 when there was no signal yet |
| 8 | Direction | both / long only / short only |
| 9 | Filters | none; daily trend (yesterday's close vs SMA20 of daily closes) with / against the trade; volatility regime (avg range above / below its 100-day median); skip Monday; skip Friday; agree (NQ's own move has the trade's sign) |
| 10 | Management | max 1 / 2 trades a day (second trade only at a later re-check, any side) |

- **Score:** development PF and R / closed DD, with dev trades >= 250 (about 5 a month). Ranking = mean of the PF rank and the R/DD rank. Never return alone.
- **Plateau:** each finalist's one-step neighbours (every searched dimension, one value either side): >= 70% profitable in development,
  neighbour median PF >= 1.05.
- **Validation pick:** best finalist by validation R / DD among those with validation total > 0 and PF >= 1.10.
  If none qualifies: REJECTED_AT_VALIDATION, raw MAIN stays.
- The pick must also beat raw MAIN on validation R / DD, otherwise NO IMPROVEMENT (raw MAIN stays).
- **OOS (once):** pass = positive with PF >= 1.10; always shown side by side with raw MAIN.

## Stage 6 on the final (native Model 4 ledger, 2019-07-16 -> 2026-11-28)
Three-way MC (1,000 runs, seed 20261104) + block bootstrap; cost stress 1x / 2x / 3x; random-entry control (200 copies, p <= 0.10);
best-day dependence; buy & hold (cached); deflated Sharpe with the configuration count. FTMO / profile sim only if it passes.

## Risk / sizing
1% of balance to the stop, rounded up (raw convention). R = net profit / 1% of the balance before the trade.
