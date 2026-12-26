# Best profile search (2026-12-25) - candidate found, NOT built
search.py (rule frozen in its docstring; dev = every 3rd weekday start 2020-01 -> 2023-12; greedy add/remove one EA, must not be worse than CURRENT on pass<=60, pass<=180, lost, funded lost 12 m; best = 3 y funded mean),
sim.py (corrected guard: Gold Breakout + G7 + G8 pending reservations, pair counted once ASSUMED), search.jsonl / search.log, PICK.json, validate.py -> RES-*.json, path2020.py -> PATH2020.json, chart2020.py -> PATH2020_*k.png, MONTHLY2020.md.
Pick (3 steps): current 12 + NQ Box B2 - Nasdaq 5M + BTC Gold Breakout lane = 12 EAs. All-starts (FTMO 1-Step $100k 0.5%): pass <=60 / <=180 55.6 / 96.5% vs 57.1 / 88.5%, lost 0.1 vs 9.3%,
median 55 vs 47 d, funded lost 12 m 0 vs 42.9%, 3 y median $196k vs $27k. Unseen 2024-25 starts: pass <=180 99.6 vs 97.5%, lost 0.4 vs 2.5%, but pass <=60 55.9 vs 70.4% (slower).
BTC lane +-7 d: 96.5 / 93.6% pass, lost 0.0 / 4.6% (robust). Single path 2020-01-01: current 4 challenges (3 accounts lost), $100k net +$412k; new 1 challenge, never lost, +$417k ($25k: +$101k vs +$106k).
Caveats: in-sample (2020-23 used for the choice); NQ Box B2 failed its own 2024 validation year; BTC lane holds weekends (FTMO funded weekend rule must be checked; weekend-flat helper skips crypto); no wrappers for BTC GB / B2 in Best 1-Step.
