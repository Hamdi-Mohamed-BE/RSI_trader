# Noise Band QL2 RAW (QuantLab video FAhbMNE5-TQ) - 2026-12-24

Rules frozen in RULES.md before any run. Native MT5 Model 1 on 24 h custom copies of Exness M1 bars (USTEC.exm1 / US500.exm1 / DE30.exm1), 2020-01-01 -> 2026-12-19,
$10k, 1% risk rounded up, one trade a day. 1R = initial stop; commission added per lot (USTEC 0.625, US500 0.25, DE30 0.623). Results R first.

| Run | Trades | /month | /day | R | PF | Win % | DD (R) | dev 2020-23 | val 2024 | OOS 2025-26 | last 12 m |
|---|---|---|---|---|---|---|---|---|---|---|---|
| NQ_MAIN (H1, 10:00-13:00 NY, 2R) | 807 | 9.7 | 0.44 | +118.4 (+230%) | 1.33 | 48.8 | 11.9 | +58.6 | +25.5 | +34.2 | +19.2 |
| NQ_RND1 (random direction) | 807 | 9.7 | 0.44 | +0.2 | 1.00 | 41.4 | 39.0 | -19.8 | +21.4 | -1.4 | +10.6 |
| NQ_RND2 (random direction) | 807 | 9.7 | 0.44 | +15.6 | 1.04 | 40.8 | 35.5 | -7.7 | 0.0 | +23.4 | +7.8 |
| SP_MAIN (M30, trail) | 1,069 | 12.8 | 0.59 | +68.8 (+124%) | 1.14 | 49.9 | 29.8 | +13.9 | +12.1 | +42.7 | +28.3 |
| DAX_MAIN (M30, Frankfurt) | 849 | 10.2 | 0.47 | +25.3 (+29%) | 1.06 | 41.8 | 22.6 | -4.0 | +6.5 | +22.8 | +4.3 |

Years (R): NQ 2020 +12.2, 2021 +22.7, 2022 +21.4, 2023 +1.7, 2024 +29.2, 2025 +13.2, 2026 +18.0. SP 2023 -7.4. DAX 2023 -11.0, 2025 +24.0, other years -0.2 to +4.2.

NQ_MAIN stage-4/6 checks (robust.py, ROBUST.json; cost = commission + negative swap + Exness M1 spread at entry, read-only export):
- Three-way MC full sample: resample red 0.0%, randomize red 0.0%; real DD worse than 10.9% of shuffles (not clumped). One-year horizon: resample 9.4%, randomize 21.4%.
- Cost stress: 2x +86.5R, 3x +54.7R, break-even 4.7x costs: PASS.
- Random-entry control (200 copies): real mean +0.147R vs random median -0.028R (p95 +0.022R), p 0.005: PASS.
- Best day / best trade removal: still strongly positive (best day +2.0R): PASS.

Verdict: NQ_MAIN PASSES the raw gate (video claim +259% / 894 trades / DD 8.9% roughly reproduced: +230% / 807 trades). SP (PF 1.14, DD 29.8R) and DAX (PF 1.06, dev negative)
FAIL on the video's published (Nasdaq) settings; the video's DAX +586% used tuned settings that are not published. Awaiting owner tag / stage 5 / profile sim. Nothing installed.
