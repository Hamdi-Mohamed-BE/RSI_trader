# USDJPY range breakouts (AlgoTradingHub G7 + G8): raw test, 2026-12-20

Rules frozen in RULES.md before any run. USDJPY M1 chart (G8 uses H1 bars), Exness, native MT5 Model 4 (real ticks only from 2026-01; generated before),
150 ms, $10,000, 1% of balance to the stop (lots rounded down), 2019-01-01 -> 2026-12-19. 1R = 1% of the balance at entry. Results in R; % = compounded, secondary.

| Version | Trades | /month | /day | Total R | R/trade | PF | Win % | Win/loss | Closed DD R | Eq DD % | Without best 5 days | % (compounded) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **G7 MAIN** (NY 20:00-23:00 range, stops at 23:00 NY, out 11:00 NY) | 2,001 | 20.9 | 0.96 | **+221.9** | +0.111 | **1.23** | 43.7 | 1.59 | 35.3 | 31.1 | +167.3 | +645% |
| G7 random hour, seed 1 | 1,549 | 16.2 | 0.75 | -26.5 | -0.017 | 0.97 | 37.9 | 1.59 | 120.0 | 72.9 | -94.1 | -35.5% |
| G7 random hour, seed 2 | 1,528 | 16.0 | 0.74 | +35.6 | +0.023 | 1.05 | 40.3 | 1.55 | 40.1 | 34.9 | -5.6 | +23.0% |
| **G8 MAIN** (Bucharest 23:00-05:00 H1 range, stops at 06:00, out 21:00) | 1,779 | 18.6 | 0.86 | **+180.6** | +0.102 | **1.24** | 45.6 | 1.48 | 30.8 | 28.1 | +138.5 | +425% |
| G8 random hour, seed 1 | 1,157 | 12.1 | 0.56 | +45.4 | +0.039 | 1.10 | 43.5 | 1.43 | 40.0 | 34.0 | +4.9 | +45.4% |
| G8 random hour, seed 2 | 1,178 | 12.3 | 0.57 | -0.4 | -0.000 | 1.00 | 43.5 | 1.30 | 36.2 | 34.3 | -28.3 | -7.1% |
| Buy & hold USDJPY (1x) | 1 | | | | | | | | | 11.0 | | +32.2% |

Periods (data_split): dev 2019-01 -> 2023-12-19, validation -> 2024-12-19, OOS -> 2026-12-19.

| | Dev R (PF, n) | Val R (PF, n) | OOS R (PF, n) | Last 12 m R (PF, n) |
|---|---|---|---|---|
| G7 | +121.6 (1.20, 1,243) | +23.9 (1.19, 255) | +76.4 (1.34, 503) | +15.3 (1.13, 248) |
| G8 | +108.5 (1.23, 1,117) | +24.5 (1.26, 226) | +47.6 (1.27, 436) | +14.8 (1.15, 219) |

Years (R): G7 2019 +0.5, 2020 +43.7, 2021 +27.1, 2022 +49.7, 2023 +0.9, 2024 +26.8, 2025 +59.4, 2026 +13.8.
G8 2019 -3.6, 2020 +33.6, 2021 +31.0, 2022 +57.8, 2023 -12.3, 2024 +28.2, 2025 +30.3, 2026 +15.6.

Gates: both PASS every raw gate. PF >= 1.15, dev and val > 0, positive without the 5 best days, >= 1 trade/month, beat both random-hour controls,
random-entry control (200 copies) G7 p 0.005 / G8 p 0.010, three-way MC resample red 0.0 / 0.1%, randomize 0.0 / 0.0%, 2x costs +195.6R / +161.5R
(break-even at 9.4x / 10.4x recorded costs). Sharpe (daily, annualised) 1.18 / 1.15; profitable months 64.6% / 61.5%; max losing streak 11 / 11.

Overlap: G7 and G8 are almost the same trade (daily corr 0.72; 1,756 shared days, 85% same side). Pick one, not both.
Daily corr with the profile's USDJPY London EA: G7 0.28, G8 0.23; on shared days 37% (G7) / 33% (G8) are opposite sides (matters for no-opposite rules).
Exits: G7 837 stop-outs / 1,164 time exits; G8 617 / 1,162.

Caveats: generated ticks before 2026; overnight / Asian session spread on real prop servers may be wider (Exness tester spread used). One trade per idea was held
over the June 2025 weekend (data gap; 3,072 close / cancel retries in the journal, harmless). Earlier related test (BM Range Breakout on FTMO USDJPY, first
breakout, 03:05-06:05 EET, close 18:55, 2021-07 ->) gave +32.7R PF 1.16 with MC randomize fail - different rules / data. Last 12 months are the weakest
complete stretch (PF 1.13 / 1.15). No optimisation run.

Survivor recommendation: G7 (more R, best OOS) as the single USDJPY range idea; G8 is a close alternative with lower DD. Next step if the owner wants:
add-to-Best-1-Step profile simulation (pass rate / income, like earlier add studies). Charts: BALANCE.png (cumulative R).
