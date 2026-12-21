# Best 1-Step - last full week (Mon 2026-12-14 -> Fri 12-18), $10k and $100k FTMO, guard vs no guard

Owner 2026-12-20. Installed no-guard package BEST1STEP-20261215-12EA, 12 native Model 4 runs (Exness, 2026-11-01 -> 12-20 warm-up; tester data to Fri 12-18 21:55 UTC;
run.py = copy of the 13-EA since-2019 runner, local Popen wrapper because the updated terminal restarts itself once), M1 bars exported read-only (export_bars.py),
build.py -> INPUTS-WEEK.json (weekend flat + 5-min marks, same transform as the since-2019 stream), week.py -> WEEK.json (fresh account Monday, 0.5% of balance,
FTMO 1-Step equity checks; guard = installed rules incl. exact-loss reserve; no guard rounds lots UP, guard DOWN with 1.5x minimum-lot fallback).

| Account | Trades | Wins | Net | Blocked | Worst day | Lowest equity |
|---|---|---|---|---|---|---|
| $10k no guard | 22 | 15 | +$769.54 (+7.7%) | 0 | Mon -$203.51 | $9,783.88 |
| $10k guard | 19 | 13 | +$591.18 (+5.9%) | 3 | Mon -$149.55 | $9,850.45 |
| $100k no guard | 22 | 15 | +$7,612.21 (+7.6%) | 0 | Mon -$2,009.60 | $97,905.73 |
| $100k guard | 19 | 13 | +$5,389.57 (+5.4%) | 3 | Mon -$1,509.79 | $98,417.65 |

Blocked ($100k guard): NEB Mon 18:30 (3 losses), MOM Thu 16:00 + NEB Fri 16:50 (2.5% open risk). $10k guard: EMA3 Mon (0.01 lot > 1.5x), NEB Mon, MOM Thu (symbol 3x).
Overnight holds: EMA3 short Mon 17:00 -> Fri 22:30 Prague (4 nights, closed by weekend flat), Nasdaq 5M short Tue -> Wed 03:37, Nasdaq 5M long Thu -> Fri 00:00.
Nothing held over the weekend (weekend flat closed EMA3 + Nasdaq 5M Fri 22:30 Prague = 16:30 NY). Selective ORB V3: no trade.
Limits: backtest prices (Exness, not FTMO), one week, 5-minute marks (intraday lows can be slightly deeper), news guard not modelled.

## Since Tue 2026-11-24 (python week.py 2026-11-24 -> RANGE-2026-11-24.json)
| Account | Trades | Wins | PF | Net | Blocked | Lowest equity (date) | Room above 10% trailing floor at the low |
|---|---|---|---|---|---|---|---|
| $10k no guard | 68 | 30 | 1.02 | +$24 | 0 | $9,040 (Dec 9) | $40 |
| $10k guard | 54 | 24 | 1.13 | +$142 | 14 | $9,332 (Dec 9) | $331 |
| $100k no guard | 68 | 30 | 1.04 | +$628 | 0 | $90,985 (Dec 9) | $973 |
| $100k guard | 55 | 25 | 1.12 | +$1,342 | 13 | $93,329 (Dec 9) | $3,317 |
Down 9% by Dec 9 (losing streak Nov 25 -> Dec 9), recovered Dec 10 / Dec 17-18. No breach, but no guard came within $973 ($100k) / $40 ($10k) of the trailing floor.
Overnight holds: 9 (mostly Nasdaq 5M); none over a weekend (weekend / holiday flat). Floor stop OFF (Ready for FTMO); with it ON the guard would have blocked entries below $92,012.

## Live demo check (live_fetch.py read-only -> LIVE-474786712.json; compare_live.py -> COMPARE-2026-12-14.json)
Account 474786712 Exness-MT5Trial15 demo, named "ORB only" but running Best 1-Step NO GUARD EAs (older install: still has Asia Breakout 290729 and Relative Strength 26120510).
Dec 14-18: 22 live trades matched the sim (same EA, side, minute); 20 of 21 closed ones exited in the same minute, avg |dR| 0.013; sum R live +12.66 vs sim +12.82.
Entry slippage USTEC -3.7..+3.3 pts (mostly < 1), gold <= 0.15, USDJPY <= 0.4 pip. Lots = 0.5% of current balance (correct).
Differences: (1) EMA3 Mon short closed live Wed 21:03 at SL 3650.00 (round number; sim kept the EA stop, held to the Friday flat) -> live then opened a Fri 13:00 EMA3 short the sim
could not (one position at a time); (2) 3 live trades from EAs no longer in the profile (Asia Breakout x2 -$90 net, RS -$528); (3) MOM Thu exit 10 pts worse (-0.13R); (4) WEEKEND FLAT NOT
ACTIVE live: Nasdaq 5M long (Fri 15:35) and EMA3 short (Fri 13:00) still open over the weekend; the sim closed Nasdaq 5M Fri 22:30 Prague.

## Live demo since 2026-11-24 (COMPARE-2026-11-24.json)
55 matched, 12 live-only, 13 sim-only; matched closed R live +7.96 vs sim +4.86; 41/54 same exit minute (avg |dR| 0.012).
Install timeline (first live deal per magic): GBQL Dec 4, MOM Dec 9, Gotobi / NEB / RS Dec 10 -> before Dec 10 the account ran an older roster (also Asia Breakout from Nov 25).
Dec 10-18 (current install): 32/32 sim trades found live, 0 sim-only; live-only = RS x2, Asia x2 (removed EAs), EMA3 Fri (after the manual-looking SL).
Before Dec 10: sim-only = EAs not yet installed live (NEB, MOM, Gotobi, GBQL) + ONB Nov 24 / USDJPY Nov 25; live-only Nasdaq 5M Nov 26 / Dec 1 / Dec 8 = DI OFF signals (old install; sim DI ON).
Manual closes (deal reason desktop / mobile): Dec 8 20:51 Nasdaq + ONB, Dec 9 Nasdaq 15:50 + 3WG 16:36, Dec 10 USDJPY 16:20, Dec 11 17:44 Nasdaq + ONB, Dec 14 18:22 RSI VWAP
(held over the weekend) -> net about +1.5R vs the sim. No holiday / weekend flat live: RSI VWAP held through Thanksgiving (TP +0.5R vs sim -0.03R), RSI VWAP over the Dec 12-13 weekend.
USDJPY London Dec 3 stopped at +0.49R (stop in profit; the EA in the sim did not move it).

## FTMO 1-Step $10k / $100k full path: challenge -> funded (+3 days) -> first reward (fullpath.py -> FULLPATH.json, FULLPATH_SUMMARY.json)
Every weekday start 2019-07-16 -> 2026-04-19 (240 days of data after each start), 12-EA since-2019 stream, week.py replay (matched the live demo).
Check vs the frozen engine (F1P-C13, $100k guard, pass <= 180 d): 80.4 / 93.1 / 100% vs 78.6 / 93.1 / 100% (dev / val / OOS) -> guard model reproduced.
BUG FOUND: the frozen f1_profile Profile.reject_reason applies ALL guard limits whatever the guard flag (only lot sizing changed), so every earlier FTMO 1-Step
"no guard" CHALLENGE result from F1.main (e.g. since-2019 C13NG 87.5%, CN8NG 94.8%) was really guarded. True no guard here: $100k pass <= 180 d 65 / 60 / 96%.
Funded no-guard results from restart.py / guard12.py overrode reject_reason and are not affected. Not fixed in the frozen engine.
$10k, all history: guard pass 88% (<= 60 d 50%), median 53 d, challenge lost 12%, first reward 81% of starts, median day 111 from start, median $887;
no guard pass 68%, median 37 d, lost 32%, reward 48%, day 75, $1,022. Last 2 years: guard 100% / 51 d / reward 100% day 94 $680; no guard 84% / 40 d / 60% day 82 $1,043.
$10k no guard is worse than $100k no guard (last 2y 84 vs 96%) because lots round UP to the minimum (US100 0.05 lot).
