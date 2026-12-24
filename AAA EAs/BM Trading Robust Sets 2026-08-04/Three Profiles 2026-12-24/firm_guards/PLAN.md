# Guarded profiles on other firms - PLAN (frozen 2026-12-24 before any search result)
Owner 2026-12-24: "create guarded profiles and run guarded rules sim for each other prop firm" + build all 4 profiles (Current 12, A, B, C) on every firm.
Engine: firm_engine.py = Best 1-Step FTMO 2-Step 2026-12-23/engine.py generalised to firm parameters (rules = Multi Firm Funded 2026-11-17 TYPES): phase targets, minimum trading
days, minimum profitable days (closed day >= +0.5% of initial, The5ers), static max loss, daily loss from the day-start BALANCE (FTMO) or the higher of day-start balance / equity
(FundingPips, The5ers, FundedNext), profit split, fee refund with the first reward, minimum payout. Day boundary = Prague midnight for every firm (approximation: FundingPips /
The5ers / FundedNext reset at their server midnight, 0-2 h apart). Guard rules as engine.py (Ld daily latch, Dr daily reserve, Oc open-risk cap, B floor buffer above the firm floor,
Hc hard daily stop, Hf hard floor stop, Tg close all at target); floor and limits use each firm's numbers.
Firms: FTMO 2-Step, FundingPips Standard, FundingPips Pro, The5ers High Stakes, FundedNext 2-Step $25k. FTMO 1-Step = the installed 1-Step guard (guarded.py, frozen engine).
Profiles: Current 12 (Best 1-Step Add Donchian INPUTS-S_3WG), A / B / C (INPUTS-PA/PB/PC).
Risk 0.5% per EA in both phases (owner rule: full risk). Grids = the 2-Step PLAN grids without the risk axis: challenge Ld off/2/3/4 x Dr off/3/4 x Oc off/2.5/4 x B off/2 x Hc off/3.5/4.5 x Tg
off/on (432); funded same + Hf off/1, Tg off (432). Daily-limit rules above the firm's daily limit are kept (inactive). FundingPips Pro (3% daily / 6% max): the same grid scaled by 0.6.
Development: challenge = starts 2020-01-01 -> 2023-12-31 every 2nd day, 365-day horizon, first attempt; objective highest pass <= 180 d, tie (0.1 point) lower median days, then fewer rules.
Funded = starts 2020-01-01 -> 2022-12-31 every 3rd day, 3-year horizon (in-sample to 2025), objective highest median 3-year income, tie ($500) lower lost by 36 m, then fewer rules.
One guard per (profile, firm, phase). Then once: history by period + MC 2,000 28-day-block paths (challenge 365 d, funded 1,096 d, rewards every 30 days, single account until breach)
for the pick and for no guard. Everything in-sample (EA settings and profile search used this history).

## Addendum 1 (2026-12-24, before any search result)
Engine fix: entries were blocked once the balance reached the target even when the minimum trading days / profitable days were not met (also in the
2-Step engine), so such attempts could never pass. Now entries are blocked at the target only when the day rules are met; otherwise the bots keep trading. Parity with the
2-Step engine was checked BEFORE this fix (234 runs, 0 mismatches); after it, differences are only attempts that reach the target before the day rules.
Ld (daily latch) is now active in the engine (the 2-Step engine accepted Ld but never used it). The first search start (stopped after a few minutes, no results read) was discarded.
- Addendum 2 (2026-12-24): official pages read today. T5_HS $100k = 4% daily / 8% max, fee $405 (NEW plan), refund with fee; FP fees $652 / $466. T5 guard grid scaled 0.8. CUR and PA were searched with the old values for T5_HS / FP and are re-run for those firms. T5 payout cap $4,000 not modelled (asked). See RULES_CHECK_2026-12-24.md.
