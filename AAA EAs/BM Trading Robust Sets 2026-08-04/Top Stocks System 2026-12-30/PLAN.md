# Top Stocks System - stage 5 optimisation plan (frozen 2026-12-30, before any grid result; owner: "run the dynamic stops etc optimizations")
Engine: engine.py (vectorised copy of raw.py; parity = the monthly top-3 buy-and-hold run must reproduce raw.py within 1%).
Split (pipeline rule, data_split.py convention): study end-exclusive 2026-12-31 -> FINAL OOS 2025-01-01 -> 2026-12-31 (2 calendar years, run ONCE after the pick),
VALIDATION 2024-01-01 -> 2025-01-01, DEVELOPMENT 2015-01-02 -> 2024-01-01. Each window starts fresh with $300.
Grid (both universes US100 / SP500):
  N 1, 2, 3, 4, 5 | update W, M, Q, Y | rank mcap, mom63, mom126, mom252 (momentum among the 20 largest)
  exit hold | ATR static 2, 3, 4, 6 | chandelier ATR 3, 4, 6, 8 | trailing % 10, 15, 20, 25, 30 | close below SMA 50, 100, 200
  filter none | spy200 (cash when SPY < SMA200 at the update) | stock200 (skip names below their own SMA200)
  = 2 x 5 x 4 x 4 x 17 x 3 = 8,160 configs.
Pass A (structure): N x update x rank x filter with exit = hold. Pass B (exits): every exit on the 30 best pass-A structures per universe (pipeline 5.2a two passes).
Objective on DEVELOPMENT: MAR = CAGR / max drawdown; must also have >= 12 trades and dev CAGR > raw MAIN dev CAGR - 2 points.
Plateau: a finalist's neighbours (one step in N, update, exit parameter) keep >= 70% of its dev MAR in median.
Pick: the 5 best plateau-passing dev configs per universe -> VALIDATION; the pick = best validation MAR among them; it is accepted only if its validation MAR
beats the raw MAIN (top 3, monthly, mcap, hold) validation MAR. Walk-forward: rolling 3-year train / 1-year test 2018-2024 over the whole grid (best train MAR -> test year),
2,000 blind random picks, p <= 0.10. Then OOS once (pick + raw MAIN + SPY/QQQ), then Monte Carlo (block bootstrap of 21-day blocks of the pick's daily returns
2015-2026, 1,000 paths x 1 year: P(losing year), DD p95). No change of rules after looking at validation / OOS.
