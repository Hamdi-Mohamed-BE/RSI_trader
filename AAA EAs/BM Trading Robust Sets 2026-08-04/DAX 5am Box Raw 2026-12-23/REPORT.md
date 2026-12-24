# DAX 5 a.m. box breakout - raw test (2026-12-23): RAW GATE PASS (small but smooth edge)
Video: Strange Labs 3eIAedfvGfI (claim $100k -> ~$450k in 10 years, max DD 11%, 3% risk). Rules / assumptions frozen in RULES.md before any run.
Exness DE30 M1 bars as custom DE30.exm1 (24 h sessions; the tester's Christmas table closes Fridays), native MT5 Model 1, $10k, $100 risk to a 7 x ATR(14, M15) stop (1R = $100),
Exness commission $0.62 / lot added, 2020-01-01 -> 2026-12-19. Times in Frankfurt: entry 11:00, exit 17:00 (checked: 09:00 / 10:00 UTC entries by EU DST, no Tuesdays).
| Version | Trades (/month, /day) | R | PF | Win | Win/loss | Closed DD R | Dev 2020-23 | Val 2024 | OOS 2025-26 | Last 12 m | w/o best 5 days |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MAIN | 262 (3.13, 0.14) | +23.7 | 1.64 | 53.8% | 1.40 | 2.6 | +8.1 | +4.8 | +10.8 | +6.9 | +16.4 |
| No trend filter | 543 (6.5, 0.30) | +25.7 | 1.31 | 50.5% | 1.28 | 4.2 | +9.9 | +5.7 | +10.1 | +7.2 | +18.1 |
| Tuesdays traded | 331 (3.96, 0.18) | +20.6 | 1.39 | 52.3% | 1.27 | 3.8 | +7.5 | +2.3 | +10.7 | +7.3 | +13.2 |
MAIN years 2020 +0.8, 2021 +0.1, 2022 +6.4, 2023 +0.8, 2024 +4.8, 2025 +4.0, 2026 +6.8 R. Native +23.7% on $10k, equity DD 2.9%. Only 5 / 262 trades hit the stop (avg loss -0.31R).
Random-entry p 0.015 (PASS); MC resample 0.1% / randomize 0% red; 2x cost +23.0R (break-even 36x). Trend filter doubles the edge per trade (+0.09 vs +0.05R); skipping Tuesday adds
(+0.09 vs +0.06R). Buy & hold DAX price only +93% (DD 42%). Claim not reproduced in size: +23.7R in 7 years = ~+71% at 3% risk without compounding (video window 10 years).
Caveats: Model 1 on M1 bars; R per trade is small because the stop is a disaster stop (7 ATR); 2021 / 2023 flat. Nothing optimised, installed or pushed.
