# Second account next to Best 1-Step (2026-12-06) - research sim, nothing built

twoacct.py -> TWOACCT.json. A = Best 1-Step as built (all 12 EAs) at 0.5%, B = one EA with max 1 new trade per FTMO day, both FTMO 1-Step, same start day;
MC 2,000 paths with the SAME 28-day blocks for A and B. No guard model (closed + 5-min marks). In-sample; the B candidates were picked on this history.
Daily correlation with A: Range Breakout gold 0.10, Noise Band US100 0.38.

| Setup | MC: at least one passes <= 30 / 60 / 90 d | B alone <= 60 d (fail <= 60 d) | History at least one <= 60 d: all / 2021-23 / val / last 2 y / last year |
|---|---|---|---|
| A alone | 15.7 / 47.8 / 73.2% | - | 53.6 / 34.5 / 52.1 / 75.2 / 78.6% |
| + Range Breakout gold 1% | 16.2 / 51.5 / 76.7% | 9.5% | - |
| + Range Breakout gold 1.5% | 23.6 / 58.3 / 80.7% | 24.9% (11.6%) | 60.0 / 35.7 / 65.5 / 83.3 / 85.5% |
| + Range Breakout gold 2% | 31.2 / 62.9 / 83.1% | 35.4% (27.6%) | 64.2 / 38.0 / 77.8 / 85.2 / 86.4% |
| + Noise Band US100 2% | 25.7 / 59.1 / 79.5% | 36.1% (40.8%) | 64.3 / 47.0 / 70.1 / 79.8 / 82.3% |

Both accounts failing within 60 d: <= 0.3% in every setup. B at 0.5-0.75% adds almost nothing (too slow).
Open issues before any build: FTMO forbids opposite positions across one client's accounts (Range Breakout gold vs the profile's gold EAs);
our no-opposite shim works per account only. Range Breakout needs DST-correct server hours, a guarded wrapper and the 1-trade rule (InpMaxTrades=1 exists).

## Addendum 1 - greedy search for other EAs (search2.py, SEARCH2_B.json / SEARCH2_one.json)
Forward selection on dev starts only (2021-10-07 -> 2023-10-06), up to 6 EAs, one risk for the basket (0.5-2%), one trade a day per EA, no guard,
stop when the gain < 1 point. Then val / OOS / last year / all + MC (2,000 shared 28-day-block paths). In-sample pool choice; OOS previously viewed.

**Mode B (account B next to Best 1-Step 0.5%, EAs not in the profile):** Relative Strength USTEC + Gold Breakout QL raw (C) + 3 Way Gold module 100, 2%,
1,537 trades / 5 y (25.6 / month, 1.18 / day).
| | dev | val | OOS | last year | all | MC |
|---|---|---|---|---|---|---|
| any passes <= 60 d | 64.1 | 66.7 | 85.2 | 86.4 | 72.7 | 66.8 |
| B fails <= 60 d | 39.7 | 47.5 | 41.9 | 38.2 | 42.2 | 45.1 |
MC any <= 30 / 60 / 90 / 180: 35.4 / 66.8 / 83.0 / 96.8 vs A + Range Breakout 2% 31.2 / 62.9 / 83.1 and A alone 15.7 / 47.8 / 73.2.
+4 points over Range Breakout, but B fails ~45% of the time (RB 28%). Not worth it.

**Mode one (single account, all positive lanes, dev fail < 10%):** Overnight Bias ORB + EMA3 + Gold Breakout QL A + 3 Way Gold module 102, 1.5%,
1,086 trades (18.1 / month, 0.83 / day). Pass <= 60 d dev 45.3 / val 52.9 / OOS 41.0 / last year 27.7 / all 45.2; fail <= 60 d 6.7 / 30.7 / 15.8 / 0 / 15.1.
MC pass <= 30 / 60 / 90 / 180: 20.1 / 38.6 / 53.2 / 68.0, fail 9.2 / 18.0 / 24.4 / 29.6. Worse than Best 1-Step (guarded 0.5% MC <= 180 d 92%, lost 2.6%).
Nothing built.
