# YouTube pair raw tests (2026-12-23) - gold 15-min ORB REJECTED; Larry Williams Nasdaq breakout FAILS the raw gate only on the 2024 check year
Rules RULES.md (from the video descriptions; audio blocked by YouTube 403). EA `EA/YouTube Pair Research EA.mq5` (0/0). MT5 native Model 1 on 24 h Dukascopy copies (USTEC.dkm1 / XAUUSD.dkm1,
Exness specs; the Exness symbols treat every Friday as closed this week), $10k, 2020-01-01 -> 2026-12-19; commission added after (USTEC $0.625, XAU $5.50 per lot). analyze.py -> RESULTS.json,
controls.py -> CONTROLS.json, CORR.json, BALANCE.png. Every weekday present (no holiday-table gap).
| Version | Trades (/month, /day) | R after commission | PF | Win | DD R | 2020-23 / 2024 check / last 2 y R | Last 12 m R |
|---|---|---|---|---|---|---|---|
| LW - Larry Williams, USTEC, 1x notional (1R = 1%) | 1,320 (15.8, 0.73) | +95.8 | 1.25 | 57.3% | 18.2 | +56.5 / -3.2 / +42.6 | +18.6 |
| LW_REV - reversal sensitivity | 1,471 (17.6, 0.81) | +91.9 | 1.22 | 55.7% | 33.6 | +36.6 / +10.5 / +44.8 | +21.3 |
| GORB - gold 15-min ORB, 1R = $100 | 2,552 (30.5, 1.40) | -13.2 | 0.99 | 34.0% | 66.9 | -25.8 / -18.1 / +30.6 | -16.8 |
LW years: 2020 +5.6, 2021 +4.1, 2022 +32.8, 2023 +12.5, 2024 -0.1, 2025 +23.0, 2026 +18.0; longs +44.2R / shorts +51.6R; without the best 5 / 10 days +71.0 / +55.5R.
LW controls: 1,000 coin-flip sides mean -14.8R, best +101.7R, p 0.001; random-entry p 0.005 PASS; Monte Carlo resample 0.5% red; 2x costs +80.0R (break-even at 6.9x costs);
randomize (drop 10% + up to 0.1R extra per trade) 0.4% red but p50 only +26.8R (thin edge per trade: +0.073R; 0.05R = ~12 NQ points here). Correlation: profile 0.36, NQ box plain 0.33, trend 0.21.
LW_REV: 2020 -17.1R; coin flip p 0.001, random entry p 0.005, randomize 5.8% red, DD clumped (worse than 96.5% of shuffles).
Video claims: LW 2010-26 futures +5 pts / trade after costs, flat 2010-17 (we test 2020+: avg +0.073R = ~+15 pts at 20k); gold ORB +$5,354 after costs at 0.1 lot 2021-07 -> 2026-11 vs ours
-$89 after commission + 1 pip (GORB_LOT01 1,984 trades vs their 2,147; before commission +$2,987 vs their +$9,666 before spread).
Verdict: GORB dropped (drop-bad-early). LW main fails the frozen raw gate on the validation year (-3.2R, PF 0.94; calendar 2024 -0.1R); every other check passes. LW_REV passes every
window but was a declared sensitivity with a 33.6R clumped drawdown. Owner decision: tag / stage 5. Nothing installed or pushed.
