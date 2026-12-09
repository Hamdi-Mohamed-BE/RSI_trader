# Paper VWAP Trend (E2) + 5-minute ORB (E3) - raw test, USTEC (2026-12-08/09)

Rules: RULES.md (frozen before any run, from the papers' full text). USTEC M1 (Exness CFD, QQQ proxy), native Model 4, $10k, 150 ms,
2019-07-16 -> 2026-11-28. Dev 2019-07 -> 2023-11, validation 2023-11 -> 2024-11, OOS 2024-11 -> 2026-11 (data_split). 1R = 1% of balance at entry.
Chart: BALANCE.png. Numbers: RESULTS.json, CONTROLS.json.

## Verdict
- **E2 VWAP Trend: REJECTED.** $10k -> $532 (-94.7%) by 2022-11 (account too small to trade after that). 147 trades / month, 6.8 / day, win 14.8%,
  PF 0.73. It loses BEFORE commission (gross -$7,063): on the CFD every 1-minute flip pays the spread. The 5-minute version also loses (-88.7%, PF 0.85,
  every year negative). Random sides lose about the same (-95%). The paper's +671% (QQQ, $0.0005/share, no slippage, no spread) is not reproducible on a CFD.
- **E3 5-minute ORB: FAILS the raw gate** (PF 1.06 < 1.15, MC fail). Rules reproduce the paper's shape (win 23.6% vs paper 24%; 4x leverage cap binds on
  almost every trade, as the paper says), but the edge is thin. ORBX (paper's "unconstrained" 20x cap) is worse (-19%).

## Results (all period, 2019-07-16 -> 2026-11-28)
| Version | Trades | /month | /day | Net % | PF | Win % | Total R | Mean R | Closed DD R | Equity DD % | Without best 5 days R |
|---|---|---|---|---|---|---|---|---|---|---|---|
| VWAP (1-min, paper) | 13,026 | 147.3 | 6.78 | -94.7 | 0.73 | 14.8 | -287.5 | -0.022 | 288.5 | 94.7 | -308.0 |
| VWAP5 (5-min) | 11,743 | 132.8 | 6.11 | -88.7 | 0.85 | 21.7 | -208.5 | -0.018 | 209.8 | 88.9 | -237.6 |
| VRAND1 (random side) | 9,181 | 103.8 | 4.78 | -94.9 | 0.60 | 33.3 | -293.7 | -0.032 | 293.7 | 94.9 | -312.4 |
| VRAND2 (random side) | 8,115 | 91.8 | 4.22 | -94.9 | 0.57 | 32.7 | -293.4 | -0.036 | 293.4 | 94.9 | -309.8 |
| **ORB (paper, 4x cap)** | 1,890 | 21.4 | 0.98 | **+56.3** | **1.06** | 23.6 | +74.8 | +0.040 | 43.4 | 40.7 | +25.5 |
| ORBX (20x cap) | 1,890 | 21.4 | 0.98 | -19.1 | 1.02 | 23.6 | +24.7 | +0.013 | 74.2 | 58.6 | -27.0 |
| ORAND1 (random side) | 1,747 | 19.8 | 0.91 | -22.8 | 0.99 | 17.2 | -5.9 | -0.003 | 56.9 | 49.5 | -48.4 |
| ORAND2 (random side) | 1,756 | 19.9 | 0.91 | +21.6 | 1.05 | 18.3 | +41.8 | +0.024 | 50.1 | 40.7 | -5.4 |

VWAP / VRAND stopped trading in 2022 (balance too small for the minimum lot); VWAP5 in 2025. Buy & hold USTEC CFD (same dates, swap included): +26.9%, DD 75.3%.

## ORB by period
| Window | Trades | /month | /day | R | PF |
|---|---|---|---|---|---|
| Dev 2019-07 -> 2023-11 | 1,117 | 21.0 | 0.97 | +55.4 | 1.08 |
| Validation 2023-11 -> 2024-11 | 259 | 21.6 | 0.99 | +0.8 | 1.01 |
| OOS 2024-11 -> 2026-11 | 514 | 21.4 | 0.98 | +18.6 | 1.06 |
| Last 12 months | 258 | 21.5 | 0.99 | -6.9 | 0.96 |
| Last 6 months | 132 | 22.0 | 1.01 | -10.2 | 0.88 |

Years (R): 2019 +4.6, 2020 +3.0, 2021 +27.7, 2022 +44.0, 2023 -23.0, 2024 +8.5, 2025 +17.8, 2026 -8.0. Buy & hold: dev -22.7%, val +15.9%, OOS +6.8%.

## ORB gates
| Gate | Result |
|---|---|
| PF >= 1.15 | FAIL (1.06) |
| Dev and validation > 0 | pass (+55.4 / +0.8R, validation is flat) |
| Without best 5 days > 0 | pass (+25.5R) |
| >= 1 trade / month | pass (21.4) |
| Beats random sides | pass (ORAND1 -5.9R, ORAND2 +41.8R) |
| Random-entry control (200 copies) | pass, p 0.065 |
| Three-way MC (resample <= 5%, randomize <= 10%) | FAIL (16.4% / 74.7%) |
| 2x costs > 0 | pass (+46.1R); 3x +17.4R |

## Notes / limits
- CFD, not QQQ: spread is in the fill prices (the paper had no spread or slippage); tick volume replaces exchange volume in VWAP.
- Ticks before 2026 are generated. Flat at 15:55 NY instead of 16:00. 7 ORB trades were held over US holidays (CFD closed early, close retried; net -$309).
- Nothing optimised, installed or pushed.
