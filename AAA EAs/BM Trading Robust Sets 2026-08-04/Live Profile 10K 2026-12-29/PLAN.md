# Live Profile 10K - plan (frozen 2026-12-29 before any portfolio result)

Owner 2026-12-29: best profile for a $10k REAL account, risk 1-3% per trade (dynamic: 1% min, 3% max), high-return EAs since 2020,
lowest DD reached, growth since 2024, worst Monte Carlo version, per-EA results, rules; "use exness".

## Data
- 26 EAs = every EA in a live package (Best1Step, Steady12, Aggressive, ProfileA, ProfileB, BestPlus16), package EX5 + inputs unchanged
  (Nasdaq 5M EMA120 + SKIP, DI ON). Native MT5 Model 1, Exness prices (USTEC/XAUUSD/USDJPY/DE30 .exm1 24 h copies, BTCUSD/UK100/ETHUSD
  broker symbols), 2020-01-01 -> 2026-12-19 excl. (`run.py`).
- Lanes (`lanes.py`): R from the initial stop, Exness commission added, weekend / holiday flat applied (crypto exempt), 5-min floating marks.
- Everything is in-sample: these EAs were already chosen and tuned with data from these years. 2024-26 was seen before; it is a check, not an untouched test.

## EA selection (standalone R, dev = 2020-01-01 -> 2023-12-31 only)
1. dev trades >= 60, dev R > 0, dev PF >= 1.20, dev average >= +0.05R per trade.
2. Positive in at least 3 of the dev years that have >= 5 trades (needs >= 2 such years; if only 2-3 years, all but one positive).
3. Rank by dev R / max closed DD (R). Add in rank order; skip an EA whose daily R correlation with an already chosen EA is > 0.50.

## Account rules (all risk schemes)
- Risk = % of CLOSED balance at entry, to the EA's initial stop. Lots rounded DOWN to 0.01; if below 0.01 lot, trade 0.01 only if it risks <= 1.5x the target.
- Total open risk (all open trades to their stops) <= 9% of balance. A new entry that does not fit is cut to the room left (if >= 0.5%), else skipped.
- Daily stop: no new entries once the day's CLOSED loss reaches 6% of the day-start balance (UTC day). Open trades keep their own stops.
- Weekend / holiday flat (as installed helper); crypto EAs exempt.
- Margin not modelled (Exness leverage assumed high enough; checked separately as max total lots).

## Risk schemes
- FIX1, FIX2, FIX3: fixed 1 / 2 / 3% every trade.
- DDL (drawdown ladder): 3% at the closed-balance peak, falling linearly to 1% at 15% below the peak, 1% beyond.
- TIER: per EA by dev R/DD rank: top third 3%, middle 2%, bottom 1%.
- TIER_DDL: TIER x drawdown factor m = 1 - (2/3) x min(DD / 15%, 1), clipped to 1-3%.

## Monte Carlo
- Weekly block bootstrap of the chosen roster (weeks 2020-2026, trades keep their week offset), 2,000 paths, seed 20261229.
  Horizons: 156 weeks (= since 2024) and 365 weeks (= since 2020). Start $10k.
- STRESS ("worst version"): same bootstrap + drop 10% of trades at random + extra cost U[0, 0.10R] per trade.
- Report median, p5, p1 and WORST path: final balance, max floating DD, lowest equity.

## Choice of the recommended scheme
Highest median MC final balance (156-week horizon) among schemes whose STRESS p95 max floating DD <= 40% and STRESS P(final < $10k) <= 10%.
If none qualifies, the lowest-risk scheme that is profitable in STRESS median.

## Addendum 1 (2026-12-29, after an engine smoke test on 8 of the 26 lanes, before selection or any profile result)
- Compounding % of balance with no limit gives impossible order sizes ($10k -> $64M at 1% over 2020-26, 20,000+ lots open). Rule added:
  risk per trade = scheme % of closed balance, but at most $2,500 per trade (keeps orders tradable; ASSUMPTION, not an Exness limit).
  The uncapped result is still reported, labelled theoretical.
- The smoke test showed a 35% closed / 37% floating DD at fixed 1% on those 8 lanes (Sep 2020 -> Feb 2021); the plan's risk schemes and choice rule are unchanged.

## Addendum 2 (2026-12-29, after the main results: no scheme met the choice gate; fallback = FIX1)
Main finding: the Jan-Feb 2024 drawdown (-41R) came from 4 Nasdaq EAs losing together (6 of 12 chosen EAs trade USTEC).
Declared extra variants (same roster, same MC seeds, same gate):
- SYM3: every scheme + open risk per symbol <= 3% of balance (entry cut to fit if >= 0.5% room, else skipped).
- FIX05: fixed 0.5% (below the owner's 1-3% range; reference only).
Choice: same gate among the SYM3 schemes; if none passes, report the lowest-risk passing option including FIX05.
