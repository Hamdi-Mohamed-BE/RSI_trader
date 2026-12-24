# The FTMO 1-Step guard
Every EA in the guarded version is compiled with the same guard. The guard sits between the EA and the broker: every order request goes through it, under one shared account lock, so all EAs see the same account state.

## What the guard enforces (FTMO install settings)
1. **Risk per entry:** 0.5% of the CURRENT balance (owner 2026-12-14; FTMO's own limits stay % of the account size). Each EA's lot is cut DOWN to fit. If even the broker minimum lot risks more, the minimum lot is traded only if it risks at most 1.5 × the budget (0.75%); otherwise the trade is skipped.
2. **Open-risk caps:** the loss if EVERY stop loss is hit (positions and pending orders with a stop) must stay ≤ 2.5% of the balance (2026-12-09); same symbol ≤ 3 × the per-entry cap (1.5%). With 12 EAs at 0.5% this allows about five open trades at once; further entries wait or are skipped.
3. **Daily loss:** FTMO's limit is 3% of the initial capital from the midnight balance (Prague time). The guard refuses an entry if the projected daily loss (closed + floating + every open stop) would exceed 2.5%, and latches the day once equity is 2.5% down.
4. **Trades per day:** at most 7 entries and 3 losing trades per day; a short wait between entries.
5. **Best-day cap:** no new entries once today's profit is ≥ 4.5% (FTMO's best-day rule: no day may be more than 50% of the total profit).
6. **Target:** in the challenge, entries stop once the +10% target is reached and the best-day rule holds.
7. **Max loss:** FTMO's 10% trailing floor from the highest end-of-day balance. The FTMO install sets **floor stop OFF**: entries continue down to the firm floor (owner choice, "it's okay to lose the account"). With floor stop ON, entries need equity ≥ floor + 2%.
8. **Withdrawals accepted:** a reward withdrawal re-bases the trailing high-water mark, and the guard keeps trading on the same login. A deposit still fails closed.
9. **Safety checks:** every entry needs a stop loss; a stop can never be removed or widened; account, server, currency and symbol are locked at install; stale quotes, unknown exposure and broker filling problems refuse the entry.
10. **Pending orders:** Gold Breakout QL places real buy / sell stop orders, admitted without the guard checks (owner 2026-12-09: "always placed"). Any other EA that would use a pending order holds the level itself and enters at market. Pending orders of any EA or manual order with a stop count as open risk; without a stop they are ignored until filled.

## Helpers (all EAs)
- **Weekend Flat:** closes EA positions and deletes EA pending orders 30 minutes before any session break of 2 hours or more, at 12:00 New York on US holiday halts, and before Good Friday, Christmas and New Year (FTMO Standard funded forbids holding over weekends; challenges are exempt but the profile flattens anyway).
- **News Guard (funded only, ±2 min):** calendar from the FTMO public API (ForexFactory fallback), refreshed daily by a scheduled task. It closes EA trades 90 s before a high-impact window and blocks new entries on the affected symbols.
- **No Opposite (OFF in the FTMO install):** refuses a new trade opposite an open position on the same symbol (needed for FundingPips).

## What is NOT modelled in the sims
- News closes were not simulated. The guard cannot be run in the MT5 tester (it refuses the tester), so guarded numbers come from a Python replay of the guard rules, not from a native run.
- The results (data from 2020) replay the guard as installed: 0.5% of the current balance per entry, total open risk ≤ 2.5% of the balance if every stop is hit, 3× per symbol. The older guard model (frozen 2026-11: total 4.5 × the per-entry cap = 2.25%, risk on the saved balance) was re-run on the earlier since-2019 trades as a check: 88.0% vs 88.1% pass within 180 days.
