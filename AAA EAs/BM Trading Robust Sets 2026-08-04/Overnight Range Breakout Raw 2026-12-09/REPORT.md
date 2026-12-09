# Overnight Range Breakout (Matteo Conti) - raw test (2026-12-09)

Rules: RULES.md (frozen before any run). Source: MatFinOg video ueVIjmC9glg (~8:40-10:10). Claim (NQ futures, 1 contract, 2021 ->): 521 trades, 53% win,
PF 1.27, ~$57k. Main feed FTMO US100 (read-only M1 export, native Model 1), cross-check Exness USTEC (Model 4). $10k, 1% risk to the stop, 2021-06-01 -> 2026-11-26.
Dev 2021-06 -> 2023-11, validation 2023-11 -> 2024-11, OOS 2024-11 -> 2026-11. Chart: BALANCE.png. Numbers: RESULTS.json, CONTROLS.json.

## Verdict: REJECTED at the raw gate
Every version loses, and none beats random sides or random entries. The claim is not reproduced on CFD prices.

| Version | Trades | /month | /day | Net % | PF | Win % | Total R | Mean R | Closed DD R | Equity DD % | Random-entry p |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MAIN (M5, both sides) | 691 | 10.5 | 0.48 | -41.8 | 0.84 | 49.2 | -51.3 | -0.074 | 55.1 | 44.1 | 0.83 FAIL |
| LONG only | 392 | 6.0 | 0.27 | -46.3 | 0.70 | 46.7 | -60.6 | -0.155 | 63.6 | 48.0 | 0.95 FAIL |
| M1 signal candle | 748 | 11.4 | 0.52 | -49.6 | 0.82 | 49.1 | -65.3 | -0.087 | 72.7 | 53.1 | 0.97 FAIL |
| RAND1 (random side) | 691 | 10.5 | 0.48 | -55.0 | 0.77 | 47.8 | -77.0 | -0.112 | 81.1 | 56.9 | - |
| RAND2 (random side) | 691 | 10.5 | 0.48 | -45.1 | 0.83 | 48.5 | -57.0 | -0.083 | 78.3 | 55.6 | - |
| EXNESS USTEC (cross-check) | 145 | 2.2 | 0.10 | -24.3 | 0.64 | 46.9 | -27.2 | -0.188 | 28.2 | 25.1 | - |

MAIN by window: dev -18.7R PF 0.85 (272 trades), validation +2.1R PF 1.04 (120), OOS -34.6R PF 0.77 (299); last 12 m -20.1R PF 0.76 (161).
Years (R): 2021 +3.1, 2022 -17.8, 2023 -6.8, 2024 +1.5, 2025 -13.1, 2026 -18.2. MC resample / randomize red 98.9% / 100%; 2x costs -94.9R.
Buy & hold FTMO US100 (same dates): +7.4%, DD 52.9%.

## Why it loses here
- Swap: the trade is held across 00:00 UTC, so the CFD charges overnight swap on almost every trade. MAIN gross -$509 vs swap/costs -$3,676 (the futures
  test in the video pays no swap). Before swap it is still about flat (PF ~0.98) and worse than random-entry copies of the same holding times.
- Exits: 263 targets, 281 stops, 147 time exits at 03:00. Median range 34.5 points, median stop 43.4 points (entry is past the range edge).
- Algovibes' rebuild agrees on the shape: 2021-22 lost, profit only from 2024 on. On FTMO prices 2024 is +1.5R and 2025-26 lose.

## Limits
- Model 1 (M1 OHLC) on FTMO: real FTMO ticks only from 2026-09-21. Exness lacks the 16:00-17:00 NY hour in 2021-22 (most nights skipped).
- Assumptions: M5 signal candle, both sides, first breakout only, entry at the next tick, 03:00 ET exit, Monday-Thursday nights.
- Nothing optimised, installed or pushed.
