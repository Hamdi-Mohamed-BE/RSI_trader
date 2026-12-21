# Best 1-Step leave-one-out (2026-12-15)

Owner: "give break down by each EA and what EA we can remove that can make the overall pass rate and income better?"

Profile: BEST1STEP-20261215-12EA (12 EAs, Relative Strength already removed). Data: the since-2019 native stream
`Best 1-Step 13 Since 2019 2026-12-15/INPUTS-C13S.json` (2019-07-16 -> 2026-12-15, 7,487 trades). Engine: that study's sims.py unchanged
(guard as installed: 0.5% of current balance, 2.5% total open risk, 3x per symbol, floor stop OFF, withdrawals accepted; FTMO 1-Step $100k;
challenge = every weekday start + 2,000 MC paths of 28-day blocks; funded = REINSTALL after each reward, 36 months).
Baseline = F1P-C13-0.50 / F1F-C13-0.50-REINSTALL of that study (same engine, same seeds).

Decision rule, written BEFORE the results. An EA is a REMOVE candidate only if, without it, ALL hold:
1. challenge MC pass <= 180 d >= baseline - 0.5 points and challenge MC accounts lost <= baseline + 0.5 points;
2. funded MC 3-year median income > baseline and funded MC accounts lost within 12 months <= baseline;
3. challenge history pass <= 180 d (all starts) not lower than baseline by more than 2 points, and the same for dev starts and OOS starts.
MC noise is roughly +-1 point on pass rates. Several removals passing -> report them; a combined cut needs its own run (not assumed additive).
Caveat: chosen on the same history it is judged on (in-sample); a removal that only wins in one period is not a removal.

## Addendum 1 (2026-12-16, after the single-removal table was seen)
Without Nasdaq Efficiency Breakout (L03) and without Overnight Bias ORB (L04) both passed the rule. Both trade the US100 New York open
and both CUT RISK (fewer accounts lost, slower passing): the same effect could come from a lower risk with all 12 EAs, which keeps their edge.
Extra runs (same engine, seeds, data): K01 = without both L03 + L04 at 0.5%; all 12 EAs at 0.40% and 0.35% per trade (B00 stream).
Reading rule (fixed now): a removal is preferred only if it beats the all-12 lower-risk version with the closest challenge accounts-lost
rate on BOTH funded 3-year median income AND challenge pass <= 60 days; otherwise the answer is "lower the risk, keep all 12".
