# Profile Nasdaq EAs on other indices (2026-12-23) - only US500 ONB / NEB pass the raw screen, and they mostly copy the USTEC trades
run.py (installed Best1Step EX5s + inputs, unchanged, New York clock, Nasdaq 5M DI ON), analyze.py -> RESULTS.json. 24 h copies of the broker's own M1 bars (USTEC / US30 / US500 .exm1 via
ImportBroker*.mq5, DE30.exm1 from the DAX box study), native MT5 Model 1, $100k 0.5%, 2020-01-01 -> 2026-12-19, Exness commission added. Screen: PF >= 1.15, dev and val > 0, positive
without the 5 best days. R from the initial order stop.
| EA | USTEC (reference) | US30 | US500 | DE30 (DAX) |
|---|---|---|---|---|
| Nasdaq 5M (DI ON) | 1,381 tr +136.3R PF 1.20 | -15.6R PF 0.98 | +36.4R PF 1.05 (val -30.2) | -28.8R PF 0.96 |
| Overnight Bias ORB | 754 tr +126.3R PF 1.40 | -13.1R PF 0.97 | **822 tr +62.0R PF 1.17, DD 21.2 (PASS)** | -32.7R PF 0.89 |
| Morning Momentum | 256 tr +122.5R PF 2.07 | +25.9R PF 1.13 (val -5.1) | +9.7R PF 1.31 (val -0.5) | 99 tr +9.0R PF 1.28 (w/o best 5 < 0) |
| Nasdaq Efficiency Breakout | 1,070 tr +245.3R PF 1.38 | -13.2R PF 0.98 | **1,082 tr +119.7R PF 1.17, DD 26.9 (PASS)** | -88.8R PF 0.84 |
| US100 Selective ORB V3 | 55 tr +9.1R | +1.5R | -8.0R | -6.1R |
US500 ONB: dev / val / OOS +24.9 / +7.6 / +29.6R, last 12 m +18.8R. US500 NEB: +72.6 / +11.4 / +35.8R, last 12 m +36.6R. But daily correlation with the USTEC version 0.60, and
69-78% of their trades fall on the same day (68-72% same side): mostly the same Nasdaq-morning bet again (the NQ box / Larry Williams FTMO lesson). US30 and DAX: nothing usable.
MOM's fixed 75-point stop is a different size on each index (not translated). Nothing optimised, installed or pushed.
