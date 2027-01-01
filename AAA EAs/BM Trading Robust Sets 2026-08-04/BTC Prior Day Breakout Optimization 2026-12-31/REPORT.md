# BTC prior-day high / low breakout - optimisation result (2026-12-31)
Decision: NO_IMPROVEMENT_AT_VALIDATION -> keep the raw rule (PLAN.md frozen before the search; engine parity exact 1,498 / 1,498 trades, +146.08R; native MT5 1,500 trades +146.8R).
- Pass A (3,888 structures): finalists anchor 08:00 UTC, 12 h range, long only, D1 SMA20 trend; dev +127 to +156R PF 1.84-1.91, but validation 2024 +15.7 / -12.2 / -13.6R
  (raw +18.3R, R/DD 1.94; best finalist R/DD 1.55) -> fail.
- Pass B (333,396 exit settings on raw + 20 best structures): finalists (opposite-side stop, break-even +1R, M15 EMA20 trail) dev PF ~2.0 but validation +0.2 to +1.0R -> fail.
- Walk-forward over pass A (diagnostic): chained +8.6R, p 0.49 -> FAIL.
- OOS 2025-26 (viewed, diagnostic): raw +31.9R PF 1.16; long only +19.5R PF 1.18; pass-A #1 +35.8R PF 1.46.
Graph OPTIMIZATION.png; year tables YEARS.json; selection SEARCH.json; walk-forward GATES.json.
