# Event Stack optimisation (2026-12-30) - IMPROVED_AT_VALIDATION but walk-forward FAIL -> NOT QUALIFIED (no merged EA built)

PLAN.md frozen first. Pass A: 16,806 combinations (each leg OFF / LONG / SHORT x 3 timings), 4,197 eligible in development (>= 2 trades/month, PF >= 1.10).
Pass B: 336 exit settings on the 3 plateau finalists. US100.h20 M1 replay, FTMO swap, spread from the bars. Dev 2020 -> 2023-12-19, val 2024, OOS 2025-26.
| Version | Trades (per month) | All R | PF | Win | DD | Val 2024 R | 2025-26 R |
|---|---|---|---|---|---|---|---|
| Raw stack (all 5 long) | 748 (8.95) | +72.0 | 1.22 | 55.7% | 34.4 | -2.9 | +31.2 |
| PICK: E1 pre-FOMC long (15:55 -> 13:55) + E2 expiry-day SHORT 09:30 -> 15:55 + E3 day-after-expiry long 09:30 -> 15:55, no exits | 222 (2.66, 0.13/day) | +52.8 | 1.78 | 57.7% | 7.6 | +7.5 | +4.1 |
MC resample / randomize red 0% / 0%; 2x cost +49.8R; walk-forward FAIL (p 0.55, chained +15.3R, 1 of 2 folds positive) -> not qualified.
Mondays and the weak-close leg were dropped by every finalist; the expiry-day session is a SHORT. 2025-26 R of the pick (+4.1R) is far below the raw stack's (+31.2R,
driven by the Monday leg). Claim (PF 1.7, 68% win, 7/7 years, $39k/contract) not reproduced: the pick has PF 1.78 but 57.7% win and few trades.

## Addendum A - fit to the reel's stats (fit.py, FIT.json, FIT.png)
2,208 leg variants (timings, LONG / SHORT, SMA200 filter, take-profit 0.25-1%, 1% stop), 7,775 combinations of the per-leg top 5.
1,513 combinations meet ALL FOUR claims on 2020-26 (PF >= 1.7, win >= 68%, 7/7 years, >= $39k per NQ contract per year). Best fit: pre-FOMC long t-1 15:55 -> t 13:55
TP 0.5%; monthly expiry Friday SHORT 09:30 -> 12:00 SL 1%; day after expiry long 09:30 -> 15:55 above SMA200 TP 0.25%; Monday after a down Friday long 09:30 -> 12:00
TP 0.25%; day down > 1% -> long next day to 12:00 above SMA200 TP 1%. 2020-26: 538 trades (6.4/month) +91.9R PF 1.89 win 75.5% DD 4.5R, 7/7 years, $48.9k/contract/yr.
ONE look at the never-searched 2017-2019 (Dukascopy US100): 187 trades -0.9R PF 0.98 win 63.1%, 1 of 3 years positive (Monday leg -6.5R PF 0.61; pre-FOMC +2.6R PF 2.66
the only clear survivor). Conclusion: the reel's stats are easy to reach by fitting 2020-26 (high win rate comes from small take-profits), and the fit does not hold on
unseen years -> a reel with these numbers can be a fitted result. Nothing built.

## Addendum B - FTMO-only test + overfitting checks (overfit.py, OVERFIT.json, OVERFIT_RANDOM.json, OVERFIT.png) -> OVERFIT
Parity: re-running the Addendum A selection gives the same fit (+91.93R, 1,513 meeting).
1. FTMO prices only 2021-02 -> 2026-12-24: 401 trades +61.4R PF 1.78 win 73.3% DD 4.5R, $43.2k/contract/yr, every year positive (same prices the fit used after 2021-09).
2. Selection on 2020-23 only (305 trades +67.6R PF 2.24 win 75.7%) traded unchanged 2024-26: 259 trades +13.6R PF 1.17 win 63.3%, $28.5k/contract/yr (3/3 years small +).
3. Random-calendar control (30 seeds): 9/30 seeds meet all four claims (frozen threshold 20%); best fits median PF 2.24 win 79% 7/7 years; real calendar 1,513 qualifying
   combinations vs random median 0 / max 677 -> the events carry some information, but claim-level stats are reachable from fake dates.
4. Neighbours: 36/44 one-step changes still meet all four claims on 2020-26 (locally stable in-sample).
5. Deflated Sharpe (7,775 trials): 0.909 < 0.95.
Verdict (frozen rule): OVERFIT. Not built.
