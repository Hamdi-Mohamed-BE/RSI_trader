# E18 first hour vs rest of day (+ overnight note) - Python raw replay 2026-12-23: FOLLOW on USTEC = lead below the PF gate; US500 / US30 no edge

RULES.md frozen first. Python replay on read-only Exness M1 bars from 2020 (not native MT5). FOLLOW = trade the first hour's (09:30-10:30 NY) direction
from 10:30 to 15:55 NY, 1x notional, 1R = 1% of price, spread charged (floors for 2025-26 zero-spread bars).

| Index | Window | Trades | /month | /day | R | PF | Win % | DD R |
|---|---|---|---|---|---|---|---|---|
| USTEC | All 2020-26 | 1,715 | 20.6 | 0.95 | +73.7 | 1.13 | 54.2 | 26.7 |
| | Dev 2020-23 | 968 | 20.5 | 0.95 | +44.4 | 1.12 | 54.4 | 26.7 |
| | Val 2024 | 249 | 20.7 | 0.95 | +18.2 | 1.36 | 55.8 | 6.2 |
| | Last 2 years | 498 | 20.5 | 0.94 | +11.1 | 1.08 | 53.0 | 14.2 |
| | Last 12 m | 254 | 20.6 | 0.95 | +7.3 | 1.11 | 52.4 | 9.4 |
| US500 | All | 1,699 | 20.5 | 0.94 | +27.1 | 1.06 | 51.8 | 28.5 |
| US30 | All | 1,705 | 20.6 | 0.95 | +0.5 | 1.00 | 50.0 | 31.7 |

USTEC years R: 2020 -7.6, 2021 +0.9, 2022 +34.4, 2023 +17.6, 2024 +14.6, 2025 +9.1, 2026 +4.7; MC resample red 2.9%. FADE loses on all three (USTEC -133.5R).
Correlation first hour vs rest of day: USTEC 0.074, US500 0.081, US30 0.033 (his Bitcoin 0.018) -> weak momentum, strongest on Nasdaq.
Verdict: USTEC FOLLOW misses the PF 1.15 gate (1.13), most R in 2022; overlaps with what Nasdaq 5M / ONB / Morning Momentum already trade (NY-open
direction on USTEC). Not a separate edge worth building. Overnight vs intraday (rSLZ401ijMM) not re-tested: his own verdict "probably not tradeable",
and our CFD Nasdaq Overnight already failed (PF 0.95) with overnight swap. Nothing installed.
