# FTMO 2-Step guard search - PLAN (frozen 2026-12-23 before any search result)
Engine: engine.py (trade level; parity with the daily-row engine checked in parity.py: pass <=180 d 82.2 vs 82.4%, lost 11.1 vs 10.9%, funded 3-y median equal at 0.5%).
Stream: installed Best 1-Step 12 EAs, 2020-01-01 -> 2026-12-15, in-sample (EA settings were chosen on this history).
Guard rules: see engine.py docstring (Ld, Dr, Oc, B, Hc, Hf, Tg) + risk r per trade (% of current balance). One guard per phase (the installer asks the phase).

Challenge grid: r 0.5/0.75/1.0/1.25%; Ld off/2/3/4%; Dr off/3/4%; Oc off/2.5/4%; B off/2%; Hc off/3.5/4.5%; Tg off/on (1,728 configs; Hf not used: closing at the
floor only ends the attempt earlier).
Funded grid: r 0.25/0.35/0.5/0.75/1.0%; Ld; Dr; Oc; B; Hc as above; Hf off/1% (2,160 configs).
Development = history starts 2020-01-01 -> 2023-12-31 (challenge: every 2nd day, 365-day horizon, first attempt; funded: every 3rd day 2020-01-01 -> 2022-12-31,
365-day horizon so it ends inside development).
Objective challenge: highest dev pass <= 180 d; tie (within 0.1 point) -> lower dev median days.
Objective funded: highest dev median 1-year income with dev 1-year funded breach <= 25%; tie -> lower breach.
Plateau: share of one-step neighbours with >= 90% of the pick's objective (reported).
Then, once: validation = 2024 starts (funded: 2023 starts), OOS = 2025-26 starts (funded: 2024-25 starts), MC 2,000 28-day-block paths over the full stream
(challenge 365 d, funded 1,096 d, 30-day rewards), against no guard at the same risk and no guard 0.5%. OOS was seen before (EAs fitted on it): not untouched.

## Addendum 1 (2026-12-23, after the final runs, before this search)
The funded pick (1-year objective: r 0.5%, Dr 3%, Oc 2.5%, Hf 1%) earned LESS over 3 years than no guard 0.5% (MC 3-y median $89.3k vs $109.9k, lost by 36 m 68.0 vs 68.7%):
the 1-year objective did not see the later breaches. Funded re-search: same rules, risk grid widened to 0.25/0.3/0.35/0.4/0.5/0.75%, objective = median 3-YEAR income
over history starts 2020-01-01 -> 2022-12-31 (every 3rd day; their 3 years run to 2025, so this objective also uses the 2023-25 data = in-sample, no untouched check);
tie (within $500) -> lower share lost by 36 months. Then MC once. The challenge pick is unchanged.
Addendum 1 result: pick r 0.4% + Dr 3% (dev 3-y median $132.2k, lost 36 m 37.4%; no guard 0.4% $127.5k / 43.4%); plateau 5/9 (risk-sensitive: 0.5% -> $88.7k).
## Addendum 2 (owner 2026-12-23: "test 1% and 0.75% risk too")
For each fixed risk 0.5 / 0.75 / 1% (both phases): the best guard AT THAT RISK by the same objectives (challenge: dev pass <=180 d; funded: dev 3-y median, tie lower lost),
fewest active rules among ties; funded 1% grid added (same rules). Then the same final runs, plus no guard at the same risk.
