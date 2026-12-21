# Donchian Channel Scalper (AlgoTradingHub template): raw test - PASSES the raw gate

Rules: RULES.md (frozen before any run). XAUUSD, M1 signal on a 175-bar H1 Donchian channel, SL 0.5% / TP 1.0% of price, trail 0.1% after +0.5%, 1% risk.
Native MT5 Model 4 (Exness, real ticks from 2026-01, generated before), $10,000, 150 ms, 2019-01-01 -> 2026-12-19. Files: RESULTS.json, CONTROLS.json, METRICS.json, BALANCE.png.

| Version | Trades | /month | /day | Return | PF | Win % | Sharpe | Consistency (profitable months) | Balance DD | Equity DD | R total | Without best 5 days |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MAIN | 260 | 2.72 | 0.13 | +63.2% | 1.51 | 61.2 | 1.15 | 61.5% | 5.9% | 6.7% | +50.2 | +41.1 |
| NOTRAIL (diagnostic) | 259 | 2.71 | 0.12 | +75.8% | 1.40 | 42.9 | 0.92 | 60.4% | 8.7% | 10.2% | +59.0 | +48.4 |
| LONG only (diagnostic) | 146 | 1.53 | 0.07 | +31.3% | 1.51 | 62.3 | 0.86 | 57.6% | 6.7% | 7.4% | +27.9 | +19.9 |
| RAND1 (random side) | 260 | 2.72 | 0.13 | +13.8% | 1.12 | 53.5 | 0.32 | 54.2% | 12.1% | 13.0% | +14.2 | +4.9 |
| RAND2 (random side) | 260 | 2.72 | 0.13 | -2.9% | 0.99 | 50.0 | -0.04 | 54.2% | 17.0% | 17.4% | -1.7 | -10.8 |
| Buy & hold XAUUSD | 1 | - | - | +81.0% (price +190%, swap -109%) | - | - | - | - | - | 52.9% | - | - |

MAIN by window (R): development 2019-23 +30.8 (PF 1.48, 167 trades) / validation 2024 +8.0 (PF 1.68, 31) / OOS 2025-26 +11.5 (PF 1.51, 62) / last 12 months +5.8 (PF 1.49, 33).
By year: 2019 +4.9, 2020 +4.7, 2021 +14.2, 2022 -0.7, 2023 +7.8, 2024 +8.0, 2025 +6.6, 2026 +4.9. Avg win 0.94R, avg loss -0.98R; average win streak 2.5, loss streak 1.6 (max 5).
Exits: 257 by stop (almost all of the winners are trailing-stop exits around +0.8-1R), 3 at the 1% target.

Gate: PF 1.51 >= 1.15 PASS; dev and validation > 0 PASS; without best 5 days +41.1R PASS; 2.7 trades a month PASS; beats both random sides PASS;
random-entry control p 0.005 PASS (random copies median -0.01R vs real +0.19R per trade); MC resample 0.0% / randomize 0.0% red PASS; 2x costs +45.0R PASS (break-even at 10.5x costs).

Correlation with Best 1-Step (daily R, 2019-07-16 -> 2026-12-15): whole 12-EA profile 0.08, Gold Breakout QL 0.27, all profile gold EAs 0.18.

Caveats: not a scalper in frequency (2.7 trades / month, about one every 8 trading days) because of the 175-hour channel and the re-arm rule; before 2026 the ticks are
generated (the 0.1% trail is sensitive to tick detail); 29,748 journal "market closed" rejects are trail updates attempted during the daily gold break (no fill affected);
the trail is read as "0.1% distance after +0.5%" (template wording "trailStep / trailAt"); OOS 2025-26 was not viewed before, but this is one template picked from 19.
No optimisation, nothing installed. Survivor for stage 5 (owner decision).
