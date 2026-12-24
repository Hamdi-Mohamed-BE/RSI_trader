# Nasdaq 5M vs QuantLab video versions (2026-12-24) - RESULT: keep the current version
Rules: RULES.md (frozen first). Installed Best 1-Step no-guard Nasdaq 5M EX5, inputs only; native MT5 Model 1, $100k, 0.5% fixed (no adaptive risk, owner), 2020-01-01 -> 2026-12-19.
Commission $0.625 / lot added; 1R = initial order stop. RESULTS.json, BALANCE.png (cumulative R).

USTEC.exm1 (Exness M1 bars, 24 h copy):
| Version | Trades | /month | /day | R | PF | Win % | Closed DD R | R/DD | Without best 5 days | Dev R | Val R | OOS R | Last 12 m R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CUR (installed, DI ON) | 1,381 | 16.5 | 0.76 | +136.3 | 1.20 | 46.6 | 27.5 | 4.96 | +107.6 | +55.5 | +23.5 | +57.3 | +37.5 |
| CUR DI OFF | 1,794 | 21.5 | 0.99 | +138.9 | 1.16 | 46.1 | 27.6 | 5.03 | +103.9 | +43.8 | +24.4 | +70.7 | +41.0 |
| VT video trail | 1,794 | 21.5 | 0.99 | +85.4 | 1.14 | 52.1 | 38.3 | 2.23 | +55.4 | +11.7 | +1.2 | +72.5 | +34.4 |
| VC video close 15:55 | 1,794 | 21.5 | 0.99 | +91.8 | 1.16 | 50.9 | 29.4 | 3.12 | +75.4 | +18.9 | +5.0 | +67.9 | +37.4 |
| VT + DI ON | 1,381 | 16.5 | 0.76 | +89.4 | 1.18 | 51.8 | 23.4 | 3.82 | +61.0 | +21.4 | +3.7 | +64.3 | +33.3 |
| VC + DI ON | 1,381 | 16.5 | 0.76 | +92.6 | 1.21 | 50.6 | 19.7 | 4.70 | +76.8 | +21.3 | +9.1 | +62.2 | +30.8 |
USTEC.dkm1 (Dukascopy M1 bars): CUR +152.8R PF 1.23 DD 22.6R; VT +109.5R PF 1.18 DD 35.7R; VC +122.2R PF 1.22 DD 26.3R - same ranking.
2023 R (Exness): CUR -1.3, VT -22.0, VC -18.8 (video says 2023 lost). Video versions match the current only in 2025-26; the current earns its lead in 2022-24.
VC held 41-48 trades past 8 h (half days / holidays when the 15:55 close falls after the session end). Not profile-simulated (VC + DI has lower DD but -44R). Nothing changed or installed.

## Addendum 1: adaptive risk (replay, ADAPTIVE.json / ADAPTIVE_SENS.json)
ADAPT f = clip(stop distance / median of the previous 60 trades, 0.5, 2) (= ATR now vs normal; average f 1.11). Exness, all 2020 -> 2026-12-19:
CUR fixed +136.3R DD 27.5 R/DD 4.96 -> ADAPT +174.6R DD 26.4 R/DD 6.62 (same average risk: +157.3R); dev R/DD 2.02 -> 3.11, val 1.24 -> 1.28, OOS 3.18 -> 4.58, 2023 -1.3 -> +5.2R, last 12 m 37.5 -> 36.0.
Every version improves R/DD (VT 2.23 -> 3.41, VC 3.12 -> 4.04, VT+DI 3.83 -> 5.12, VC+DI 4.70 -> 5.32); Dukascopy CUR 6.75 -> 7.13. Inverse control (less risk when volatile) worse everywhere (CUR 3.07).
Sensitivity: every lookback 20-250 and cap 1.5-3x beats fixed on CUR (R/DD 6.3-7.4). Ranking unchanged: current + adaptive best. Needs an EA change (+ guard per-entry cap: 2x = 1% of balance) before any profile use. Not built.
