# Nasdaq "Riptide" IBS raw test — REJECTED at the raw gate (validation year loses)

Rules: RULES.md (frozen before any run). USTEC (Exness Nasdaq 100 CFD), native MT5 Model 4, $100k, 1x notional, long only, no stop.
15:55 NY: flat & close location <= 0.20 of the day's 09:30-now range -> buy; long & >= 0.80 -> sell. Results: RESULTS.json (study.py report).
"R" = net / 1% of balance (= % return units). Real ticks only from 2026-01; earlier ticks generated.

## All period 2019-07-16 -> 2026-11-28 (7.4 years)
| Version | Trades | /month | /day | Return | PF | Win | Closed DD (R) | Equity DD | Swap | MC resample / randomize red |
|---|---|---|---|---|---|---|---|---|---|---|
| MAIN 0.2 / 0.8 | 233 | 2.63 | 0.12 | +122.9% | 1.58 | 66.5% | 22.6 | 26.6% | -$72.3k | 1.1% / 0% |
| T10 0.1 / 0.9 | 130 | 1.47 | 0.07 | +193.4% | 2.63 | 69.2% | 9.5 | 14.4% | -$81.5k | 0% / 0% |
| T30 0.3 / 0.7 | 321 | 3.63 | 0.17 | +170.9% | 1.62 | 63.9% | 15.7 | 20.3% | -$78.6k | 0.2% / 0% |
| RAND1 (random entry, same exit) | 225 | 2.54 | 0.12 | -8.6% | 0.98 | 63.1% | 26.1 | 30.7% | -$41.9k | 53% / 91% |
| RAND2 | 220 | 2.49 | 0.11 | +26.7% | 1.18 | 60.5% | 22.2 | 26.9% | -$44.2k | 20% / 3% |
| Buy & hold USTEC CFD | 1 | - | - | +26.9% | - | - | - | 75.3% | (in return) | - |

MAIN split (R): dev 2019-07 -> 2023-11 +75.0 PF 1.76 (154 trades); validation 2023-11 -> 2024-11 **-4.0 PF 0.81** (27); OOS 2024-11 -> 2026-11 +14.6 PF 1.49 (52).
MAIN years (R): 2019 +0.1, 2020 +48.1, 2021 +18.8, 2022 -13.2, 2023 +20.3, 2024 +2.3, 2025 +7.9, 2026 +1.4.

## MAIN standard windows (fresh $100k each, end 2026-11-28)
| Window | Trades | /month | /day | Return | PF | Win | Equity DD | Without 5 best days | Buy & hold (DD) |
|---|---|---|---|---|---|---|---|---|---|
| 6m | 16 | 2.65 | 0.12 | -0.9% | 0.94 | 50.0% | 11.4% | -8.4R | -14.4% (22.1%) |
| 1y | 26 | 2.17 | 0.10 | +4.9% | 1.35 | 57.7% | 11.4% | -5.4R | -3.4% (23.5%) |
| 3y | 79 | 2.19 | 0.10 | +9.5% | 1.21 | 62.0% | 17.6% | -3.1R | +24.8% (33.4%) |
| 5y | 151 | 2.52 | 0.12 | +16.2% | 1.16 | 62.9% | 26.5% | -2.3R | -4.7% (50.5%) |

## Gate (MAIN)
PF >= 1.15 PASS · dev and val > 0 **FAIL** (val -4.0R) · without 5 best days PASS (+57R all) · >= 1 trade/month PASS · beats RAND1/RAND2 PASS ·
MC PASS · 2x costs PASS. -> REJECTED_AT_RAW_GATE (one failed item). T10 / T30 are sensitivities, not candidates (post hoc).

## Versus the post
Claim: 474 trades, 71.3% win, DD 15.7% vs Nasdaq 37.7%, +1,363% vs +820% buy & hold. Not reproduced: 233 trades / 66.5% / equity DD 26.6% here.
The post's history is far longer (likely the cash index / QQQ since ~2010, no financing cost); our CFD data start 2019-07.
Swap is the main cost: -$72k on +$123k net for MAIN (median hold 3 days). The close-location signal is real vs random entries (RAND -3R / +29R vs +86R),
but most of the profit is 2020-21; the last 3 and 5 years are thin (+9.5% / +16.2%, all windows negative without the 5 best days).

Visual-mode smoke run `native/nw-USTEC-VISUALCHECK-1m` (harness check only, not a result). Nothing installed or pushed.
