# P5 robustness checks (frozen 2026-12-30, before any result)
P5 = when a signal does not fit, close lower-ranked open trades that are at >= +0.5R open profit (lowest rank first) until it fits; else normal shrink.
Check A - ranking: the P5 gain must not depend on the exact ranking. Same 2022-26 Steady stream and tests as P5, ranking replaced by
  (A1) profit factor per EA on 2022-01-03 -> 2023-12-31; (A2-A4) three random rankings (seeds 1, 2, 3).
  PASS if A1 beats P0 on 3-year funded mean with 0% challenges and funded accounts lost (all starts and 2024-25 starts). Random rankings are reported (they show how much of
  the gain comes from freeing room at all vs from the ranking).
Check B - untouched 2017-2020: Steady as installed (13 charts + Nasdaq 5M) on the 2017-01-02 -> 2020-12-31 FTMO-price streams (FTMO Out Of Sample 2018-2019 2026-12-27,
  S8 = 0.008R FTMO slippage per trade, US100 = Dukascopy), ranking = the same 2022-23 ranking (no look at 2017-20). P0 vs P5: every weekday start 2017-01-02 -> 2020-06-30,
  challenge up to 365 d, funded to data end; single paths from 2017-01-02 and 2018-01-02. PASS if P5 is not worse than P0 on challenges lost, funded lost and money.
