# Single EA, 2% risk, max 1 trade a day - FTMO 1-Step / 2-Step scan (2026-12-05)

scan.py -> SCAN.json. 44 lanes, 2021-10 -> 2026-10, every weekday start + MC 2,000 x 28-day blocks. In-sample (EA chosen on the scored history).
Full EA lanes have no weekend flat. Best FTMO 1-Step (MC pass <= 60 d / failed <= 60 d / median days; last-year history <= 60 d; all-history <= 180 d / failed):
- Noise Band USTEC 38.0% / 38% / 37 d; last year 47.7%; all 51% / 48%.
- Range Breakout gold (CRB) 35.0% / 29% / 44 d; last year 70.5% (dev only 11.7%); all 47% / 52%.
- Overnight Bias ORB 32.0% / 17% / 62 d; last year 25.0%; all 72.7% / 27%.
- Relative Strength 32.4% / 16% / 61 d; XAU Weakness 30.1% / 55%; Nasdaq 5M at full 2% 20.2% / 77%.
FTMO 2-Step best: Nasdaq 5M 25.5% <= 60 d. No single EA at 2% matches the guarded profile at 0.5% (42.6% <= 60 d, 92.3% <= 180 d, 2.6% lost).
