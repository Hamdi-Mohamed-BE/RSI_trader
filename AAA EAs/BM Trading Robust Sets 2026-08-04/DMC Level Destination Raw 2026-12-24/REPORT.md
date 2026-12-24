# DMC level destination (short Vw04ZoQPjrI) - our version REJECTED; as a filter on our DMC EAs only the TREND part helps
RULES.md (our assumptions, frozen first). MT5 Model 1, USTEC.exm1 / XAUUSD.exm1 (24 h Exness bars), $10k, 1% risk, 2020-01-01 -> 2026-12-19, commission added.
## 1. Our standalone version (09:30 NY, trend side, target = top-ranked untested daily level 0.5-3 ATR away, stop same distance, flat 15:55)
| | Trades (/month, /day) | R | PF | Win | DD | 2020-23 / 2024 / last 2 y / last 12 m |
|---|---|---|---|---|---|---|
| US100 | 454 (5.4, 0.25) | -7.3R | 0.92 | 47.4% | 12.7R | +2.0 / -4.9 / -4.4 / -5.3 |
| Gold | 459 (5.5, 0.25) | +4.1R | 1.09 | 51.6% | 6.1R | +1.4 / +0.9 / +1.7 / +0.2 |
Most trades end at the 15:55 flat (US100 402 of 454): daily levels are too far for one session. Dropped after MAIN (owner: drop bad ideas early); no controls run.
## 2. As a filter on our 3 DMC EAs (Full EA installer inputs, unchanged; filter.py post-filter of their own trades)
| EA / filter | Trades | R | PF | DD | 2020-23 / 2024 / last 2 y / last 12 m |
|---|---|---|---|---|---|
| DMC Current XAU: none / TREND / DEST / BOTH | 453 / 206 / 146 / 67 | +12.9 / +18.1 / +1.3 / +6.8 | 1.05 / 1.14 / 1.01 / 1.16 | 50.5 / 24.7 / 24.1 / 7.5 | none -34.5 / +18.2 / +29.2 / +11.6; TREND -14.2 / +8.5 / +23.7 / +9.0 |
| DMC Fresh XAU: none / TREND / DEST / BOTH | 119 / 66 / 39 / 24 | +21.4 / +21.0 / +11.8 / +12.0 | 1.31 / 1.57 / 1.51 / 1.91 | 16.2 / 9.1 / 6.1 / 5.0 | none +2.5 / +1.6 / +17.3 / +10.7; TREND +4.0 / +2.8 / +14.2 / +8.2 |
| DMC Fresh US100: none / TREND / DEST / BOTH | 133 / 69 / 37 / 17 | +0.8 / +5.7 / +3.0 / -0.1 | 1.01 / 1.17 / 1.19 / 0.98 | 21.5 / 11.1 / 5.4 / 2.0 | none -14.1 / +6.8 / +8.1 / -1.9; TREND -3.6 / +1.7 / +7.6 / -4.2 |
TREND (only trade with the D1 EMA50 trend) keeps ~half the trades, about the same or more R, and halves the drawdown on all three; the untested-level "destination" (DEST) cuts
trades to ~1/3 with no consistent gain. Caveats: post-filter (a skipped trade cannot free the EA for another entry), 3 filters tried, small samples (DMC Fresh 66-69 trades).
Nothing changed in any EA or BAT.
