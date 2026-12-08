# Viewer Nasdaq day trade (Algovibes E1), raw test, 2026-12-08

Owner: "E1 - start with this one". Rules: `RULES.md` (frozen before any run; source = the video description in `source/`). Research only.
Nothing installed, no live terminal touched.

## Method
- **EA:** `EA/Viewer Nasdaq Day Trade Research EA.mq5` (v1.00, 0 errors / 0 warnings), M5 chart, New York clock.
  - Rules: close above a rising SMA16, an 8-bar breakout, efficiency ratio over 20 bars > 0.40, close outside the 14-day noise band.
  - Signal bars close 09:40-15:00 NY. Stop 2 ATR, trailing stop 3.5 ATR, flat 15:55. Shorts are mirrored.
- **Native MT5 Model 4:** Exness CFDs, $10k, 1% risk to the initial stop (lots rounded UP), 150 ms delay, 2019-07-16 → 2026-11-28.
  - Trades start in late 2019: the noise band needs 14 complete sessions.
  - Ticks before 2026-01 are generated.
- **Windows** (data_split): dev → 2023-11-28, validation → 2024-11-28, OOS → 2026-11-28. R = net P&L / 1% of balance.
- **Smoke run** (2 months, `native-smoke/`, not a result): 26 trades, all entries 09:40-15:00 NY, all closed by 15:55.

## Results (native)
| Version | Trades | /month | /day | R | PF | Win % | Avg win / loss R | Return | Equity DD | Closed DD R | Worst day R | Without best 5 days |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **USTEC MAIN** | 1,125 | 12.7 | 0.59 | **+163.6** | 1.28 | 38.7 | +1.70 / −0.84 | +346.7% | 24.3% | 25.0 | −3.69 | +123.5 |
| **USTEC EXIT** (no trailing stop) | 1,075 | 12.2 | 0.56 | **+234.3** | 1.36 | 38.3 | +2.16 / −0.99 | +764.7% | 25.5% | 25.3 | −3.69 | +192.4 |
| USTEC RAND1 (random side) | 1,426 | 16.1 | 0.74 | −26.1 | 0.97 | 33.5 | | −33.6% | 55.0% | 68.3 | | |
| USTEC RAND2 (random side) | 1,427 | 16.1 | 0.74 | −19.3 | 0.98 | 35.3 | | −28.3% | 49.8% | 62.2 | | |
| US500 MAIN | 1,130 | 12.8 | 0.59 | +70.4 | 1.11 | 35.7 | | +75.0% | 25.5% | 25.7 | −3.22 | +20.8 |
| US30 MAIN | 1,154 | 13.1 | 0.60 | +53.9 | 1.09 | 36.7 | | +50.7% | 31.2% | 33.7 | −3.45 | +8.2 |

**Split (R / PF / trades)**
| Version | Dev 2019-23 | Val 2023-24 | OOS 2024-26 | Last 12 months | Last 6 months |
|---|---|---|---|---|---|
| USTEC MAIN | +66.3 / 1.19 / 669 | +23.7 / 1.26 / 167 | +73.6 / 1.55 / 289 | +42.5 / 1.68 / 141 | +31.6 / 2.17 / 67 |
| USTEC EXIT | +138.7 / 1.35 / 634 | +20.8 / 1.20 / 163 | +74.7 / 1.47 / 278 | +43.7 / 1.59 / 135 | +32.0 / 1.92 / 64 |
| US500 MAIN | +34.5 / 1.10 / 638 | +1.2 / 1.01 / 172 | +34.6 / 1.20 / 320 | +31.6 / 1.41 / 150 | +16.1 / 1.35 / 82 |
| US30 MAIN | +16.0 / 1.05 / 647 | +5.5 / 1.06 / 184 | +32.4 / 1.20 / 323 | +2.2 / 1.03 / 154 | −4.5 / 0.90 / 81 |

**Years (R)**
| | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|
| USTEC MAIN | −0.5 | −3.8 | +7.7 | +41.3 | +17.4 | +45.1 | +15.7 | +40.7 |
| USTEC EXIT | −3.3 | +13.0 | +29.6 | +76.5 | +16.5 | +42.0 | +18.7 | +41.2 |
| US500 MAIN | +0.2 | −9.8 | +8.9 | +34.4 | −0.5 | +15.6 | −7.8 | +29.5 |
| US30 MAIN | +6.6 | −13.4 | +11.3 | +26.6 | −14.4 | +14.8 | +19.4 | +3.0 |

![balance](BALANCE.png)

## Raw gate (PIPELINE.md)
| Check | USTEC MAIN | USTEC EXIT | US500 | US30 |
|---|---|---|---|---|
| PF ≥ 1.15 | 1.28 ✓ | 1.36 ✓ | 1.11 ✗ | 1.09 ✗ |
| Dev and validation positive | ✓ | ✓ | ✓ (val +1.2) | ✓ |
| Beats random side (−26 / −19R) | ✓ | ✓ | | |
| Random-entry control (200 copies; p ≤ 0.10) | p 0.005 ✓ | p 0.005 ✓ | p 0.030 ✓ | p 0.0995 ✓ |
| MC resample red ≤ 5% / randomize ≤ 10% | 0 / 0% ✓ | 0 / 0% ✓ | 9.6 / 20.7% ✗ | 14.0 / 54.5% ✗ |
| 2x costs | +146.3R ✓ | +217.9R ✓ | +39.1R ✓ | +44.1R ✓ |
| Without the best 5 days | +123.5R ✓ | +192.4R ✓ | +20.8R ✓ | +8.2R ✓ |
| **Verdict** | **PASS** | **PASS** | FAIL | FAIL |

Other checks:
- **Drawdown luck (reshuffle):** the real DD is worse than only 48% (MAIN) / 50% (EXIT) of 1,000 shuffles, so losses are not clumped. Shuffle DD p95 is 38R; losing streak p95 is 18 (median 12).
- **Buy & hold** (Exness CFD with swap, cached where identical):
  - USTEC: all +26.9% (DD 75%), last 12 months −3.4%, 5y −4.7%.
  - US500: +2.2%. US30: −14.9%.
  - The strategy beats buy & hold on every index.

## Versus the video's claim (CME futures, 2020-01 → 2026-11, 1 tick slippage + commission)
| | Claim | Ours (CFD, 2019-07 → 2026-11) |
|---|---|---|
| Main | 1,020 trades, +197R, PF 1.40, 40% win | 1,125 trades, +163.6R, PF 1.28, 38.7% win |
| No trailing stop | +270R, DD 16R | +234.3R, closed DD 25.3R |
| Random direction | median +60R, best +131R | −26R / −19R (2 runs) |
| S&P 500 / Dow | +135R / +47R | +70R / +54R |
| Every year positive | yes | no: 2019 −0.5R and 2020 −3.8R (MAIN); EXIT 2019 −3.3R |

**Largely reproduced on CFD prices.** The edge is smaller, which is expected with CFD spread vs futures. The no-trailing exit is better, as he found.

## Caveats
- **Holiday half-days:** on 2-3 US holiday half-days (2024-11-29, 2024-12-24, 2025-07-03), the CFD stopped quoting before 15:55, so the 15:55 close failed and the trade was held to the next session. These were 2 / 3 trades, +5.3R / +6.5R (MAIN / EXIT).
  - Without them: MAIN +158.3R, EXIT +227.9R.
  - A live EA needs a holiday early-close rule (the Calyx Weekend Flat helper already closes before holiday halts).
- Ticks before 2026 are generated. Spread is Exness's; no extra slippage modelled. Most R came in 2022 and 2024-26. 2019-21 is about flat.
- Assumptions frozen in RULES.md: SMA (not EMA); trail from the highest high since entry with the current ATR; no daily trade limit.
- **Overlap with the profile:** it uses the same noise band as Noise Area and the same market as Nasdaq 5M / ONB / Morning Momentum. Correlation with Best 1-Step is not yet measured.
  - Noise Band USTEC hurt the 1-Step pass rate even though it passed its own raw gate.
- The EXIT version is the video's post-hoc alternative. Picking it over MAIN is a choice made after seeing both results.

## Recommendation
- **USTEC passes the raw gate (both MAIN and EXIT).** US500 / US30 fail (PF < 1.15, MC) and are not survivors.
- **Next (owner decision):**
  1. A Best 1-Step add-on sim, as done for Gotobi: correlation with the profile's USTEC EAs, guarded 1-Step pass rate, funded income. It needs a holiday early-close rule before any build.
  2. Stage 5 optimisation, only if approved.
- No optimisation was done.

Files:
- Scripts: `study.py` (ea / native / buyhold / report), `controls.py`, `chart.py`, `smoke.py`.
- Results: `RESULTS.json`, `CONTROLS.json`, `BALANCE.png`.
- Folders: `native/`, `native-smoke/`, `buy-hold-native/`, `source/video.description`.
