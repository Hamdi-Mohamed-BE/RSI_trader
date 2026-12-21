# Gold reopen scalp - Dukascopy real-tick replay, 2020-01-01 -> 2026-12-17 (replay.py, REPLAY.json). Frozen RULES.md, 150 ms fills at bid / ask, no commission. 1R = 1% risk unit (fixed, no compounding).
| Window | Sessions | Trades | R | Mean R / session | PF | Session win | Closed DD |
|---|---|---|---|---|---|---|---|
| All 2020 -> 2026-12 | 899 (10.8/month) | 1,666 | -1,742.4R | -1.94 | 0.15 | 19.2% | 1,742R |
| Development 2020 -> 2023-12 | 458 | 858 | -1,034.7R | -2.26 | 0.07 | 15.3% | |
| Validation 2023-12 -> 2024-12 | 92 | 164 | -90.1R | -0.98 | 0.28 | 23.9% | |
| OOS 2024-12 -> 2026-12 | 349 | 644 | -617.6R | -1.77 | 0.23 | 23.2% | |
| Last 12 months | 213 | 401 | -489.2R | -2.30 | 0.13 | 19.7% | |
Years (R): 2020 -616.8, 2021 -137.0, 2022 -180.2, 2023 -107.0, 2024 -85.8, 2025 -138.8, 2026 -476.7. Every year loses. Three-way MC 100% red.
Reopen spread (first tick after 18:00 NY): median $1.54, p90 $4.01; entry spread = 69% of K (median). 899 of 1,790 evenings reach K within 120 s.

## MT5 vs Python on the SAME days (2026 winter months, the only valid MT5 sample)
| Source | Sessions | R | Entry spread (median) |
|---|---|---|---|
| MT5 native, Exness real ticks | 63 | +27.9R | $0.05 (reopen tick $0.10) |
| Python replay, Dukascopy real ticks | 68 | -133.5R | $2.25 |
Same rules, same days: the whole gap is the reopen spread. Exness's recorded reopen ticks show almost no spread; Dukascopy shows ~K. A live demo
measurement of the Exness reopen spread at 18:00 NY would settle which is realistic; until then the MT5 result is NOT trusted. VERDICT: REJECTED.
