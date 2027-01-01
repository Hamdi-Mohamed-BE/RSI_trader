# BTC real commission resim (2026-12-31)

`resim.py` -> `RESULTS.json`. The BTCUSD commission is now FTMO's measured rate, 0.032% per side (it was the Exness $4.375 per lot round trip).
- Engines are unchanged: 2-Step $25k uses the firm engine; 1-Step $25k uses compare.py.
- Starts: IN = 2022-01 -> 2025-12 starts; OOS = 2020-01 -> 2021-06 starts.
- The ORIG, BTCC and NOBTC rows below are explained in the definitions at the end.

BTC lane R: IN +28.6 -> +10.3 (750 trades); OOS +31.4 -> +36.1 (lower BTC prices meant cheaper % commission).

| Profile / account | Version | IN pass <=180 / lost / funded lost 12 m / paid 12 m median | OOS same |
|---|---|---|---|
| Best Plus 16, 2-Step 0.25% | ORIG | 95.0 / 0 / 5.3 / $16,971 | 100 / 0 / 0 / $16,011 |
| | BTCC | 95.0 / 0 / 5.2 / $16,792 | 100 / 0 / 0 / $15,933 |
| | NOBTC | 95.0 / 0 / 2.0 / $16,475 | 100 / 0 / 0 / $16,455 |
| Best Plus 16, 1-Step 0.25% / 0.20% | ORIG | 97.0 / 0.8 / 0 / $13,762 | 100 / 0 / 0 / $12,564 |
| | BTCC | 97.0 / 0.8 / 0 / $13,699 | 100 / 0 / 0 / $12,478 |
| | NOBTC | 97.1 / 0.6 / 0 / $13,292 | 100 / 0 / 0 / $12,252 |
| Steady 12, 1-Step 0.5% | ORIG | 95.2 / 0 / 0 / $14,240 | 93.1 / 0 / 0 / $9,799 |
| | BTCC | 94.4 / 0.4 / 8.8 / $13,451 | 92.5 / 0 / 0 / $9,864 |
| | NOBTC | 95.2 / 4.8 / 53.6 / $14,617 | 88.9 / 11.1 / 100 / $7,982 |

2026 2-Step path at 0.25%:
- Best Plus 16: net $12,538 (ORIG), $12,360 (BTCC), $12,548 (NOBTC).
- Steady 12: $9,920 / $9,744 / $10,032.

Verdict: keep BTC.
- Best Plus 16: the real commission changes almost nothing (-$60 to -$180 a year), and removing BTC is not clearly better.
- Steady 12: removing BTC makes its 1-Step funded account much less safe.

Definitions:
- ORIG = as simulated before.
- BTCC = the real FTMO BTC commission.
- NOBTC = the BTC chart removed.
- "funded lost 12 m" = the share of funded accounts lost within 12 months.
