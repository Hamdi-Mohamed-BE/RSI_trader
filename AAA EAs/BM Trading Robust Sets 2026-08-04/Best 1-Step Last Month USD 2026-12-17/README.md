# Best 1-Step, last month in USD (2026-12-17)
Owner: "simulate the last month results for the profile on usd, risk 0.5 on 100k acc and break it down". month.py -> RESULTS.json.
Profile BEST1STEP-20261215-12EA. Trades = the profile's native stream (INPUTS-C13S: installed no-guard EX5s, Exness Model 4, Nasdaq DI ON, weekend flat),
entries 2026-11-14 -> 2026-12-14 23:49 UTC (tester data end). One $100k account, 0.5% of closed balance per trade, lot rounding not modelled.
Main = no guard (the no-guard package). Check = FTMO 1-Step guard open-risk caps only (2.5% total, 1.5% per symbol).

No guard: 78 trades (2.5/day), -$3,362 (-3.4%, -6.6R), PF 0.79, win 44.9%, closed DD $9,501, floating DD $9,766, lowest equity $95,934,
best day 11-19 +$2,375, worst day 12-09 -$2,479; weeks +$5,239 / -$3,780 / -$1,903 / -$979 / -$1,939 (Dec 14 only).
Winners: ORB VP VC +$1,243, Gold Breakout QL +$1,091, RSI VWAP +$857, EMA3 +$670, Gotobi +$636, USDJPY London +$318.
Losers: Nasdaq 5M -$3,454 (17 trades, win 29%), MOM -$1,517 (3/3 lost), ONB -$1,173, NEB -$1,095, 3WG -$938. US100 EAs -$7,238 together.
Guard caps: 5 entries blocked, -$2,775. History: 31-day windows 2019-26 mean +11.2R, 22.7% negative, 10.3% at or below -6.6R.
Calendar November +42.8R (best month); December to the 14th -10.4R.

## Last 3 months (python month.py 2026-09-14 -3M -> RESULTS-3M.json), entries 2026-09-14 -> 2026-12-14
No guard: 243 trades (~81/month, 3.6/day), +$45,366 (+45.4%, +78.2R; flat $500/trade would be ~+$39.1k), PF 1.82, win 51.0%,
closed DD $14,292, floating DD $14,690 (peak $158.7k on 11-23), lowest equity $97,787 (September); best day 11-05 +$14,354, worst 12-09 -$3,729.
Months: Sep (from 14th) +$8,755, Oct +$16,197, Nov +$27,956, Dec to 14th -$7,543. Top 5 days = $39.2k of the $45.4k.
Guard caps: 13 blocked, +$44,772. Losers: 3WG -$1,854, USDJPY London -$1,355, Selective V3 -$32 (1 trade).

## Last 12 months (python month.py 2025-12-14 -12M -> RESULTS-12M.json), entries 2025-12-14 -> 2026-12-14
No guard: 922 trades (~77/month, 3.6/day), +$171,649 (+171.6% compounding, +208.1R; flat $500/trade ~ +$104k), PF 1.62, win 50.1%,
closed DD $26,708 (9.0% of the $296.6k peak, 11-23 -> 12-09), floating DD $27,451, lowest equity $99,266; best day 11-05 +$26,823, worst 12-09 -$6,969.
1 losing month (Dec to the 14th); Jan / May about flat. Top 5 days = $79.7k; top 10 days = 71% of the profit. 3WG the only EA below zero in $ (+2.2R).
Guard caps: 51 blocked, +$165,246.

## Last 12 months WITH vs WITHOUT the guard (guard12.py -> GUARD12-*.json), owner 2026-12-17
Frozen FTMO 1-Step funded engine of Best 1-Step 13 Since 2019/sims.py (INSTALLED guard: 0.5% of current balance, 2.5% open risk, 3x symbol, daily reserve /
latch 2.5%, best-day 4.5%, 7 entries / 3 losses a day, floor buffer OFF; FTMO trailing 10% EOD + 3% daily checked). One start 2025-12-15, 365 days, $100k, 0.5%.
A) Funded account, rewards every 14 days (90% split, best-day <= 50% rule):
   no guard W12NG: 920 trades, closed profit $107,310, 8 rewards, $100,435 paid, end balance $95,714, worst day -$2,451, max equity DD $9,538, no breach.
   guard    W12  : 750 trades (171 blocked), closed profit $85,916, 7 rewards, $79,901 paid, end balance $97,137, worst day -$1,681, max equity DD $6,622, no breach.
B) No withdrawals (balance compounds, FTMO $ limits stay at $3k daily / $10k trailing):
   no guard G12NG: FTMO 3% DAILY BREACH 2026-06-12 (that day -$3,224 at a ~$163.8k balance); 451 trades, balance $160,576 when the account failed.
   guard    G12  : 650 trades (272 blocked, 240 by the 2.5% daily reserve), +$97,468 -> $197,468, worst day -$2,216, max equity DD $9,743, no breach.
   (plain account without FTMO rules, month.py: +$171,649.)
One start date, in-sample backtest; news guard closes not modelled.

## Last 3 years, month by month (restart.py W36NG W36 start=2023-12-15 days=1096 -> RESTART-W36NG-W36.json, month36.py -> MONTH36.md)
A single funded account breaches FTMO's 10% trailing limit on 2024-01-30 (no guard) / 2024-01-31 (guard): peak ~$109.8k on 2024-01-10, then -$10k in 3 weeks.
Run as a sequence: a new $100k funded account the day after each breach (challenge time and fee NOT modelled).
No guard: 2,901 trades, 5 accounts / 4 lost (2024-01-30 trailing, 2024-04-04 trailing, 2024-06-27 daily, 2025-07-29 trailing), rewards paid $267,462.
Guard   : 2,394 trades, 2 accounts / 1 lost (2024-01-31 trailing), rewards paid $208,868 (account 2 ran 2024-02-01 -> 2026-12-15, $205,194).
Rough cost of the extra breaches (estimate, not simulated): FTMO 1-Step fee EUR 499 each + ~2 months to re-pass at ~$7k/month of rewards per lost account.

## 3 years with the guard FLOOR STOP ON (restart.py W36F / W36FR; MONTH36_FLOOR.md)
Floor stop = installed default (FTMO1FloorStop=true, 2% buffer above the trailing floor; Ready for FTMO sets it OFF). Sim: F1 FLOOR_BUFFER 0.02 (patched globals).
W36F (single account): never breaches, but FROZEN from 2024-01-19 (last trade closed 01-23, balance $99,120, 2,815 entries blocked); 3 years = $3,674 paid.
W36FR (new account after a freeze = nothing open and entries blocked at the buffer): 5 accounts, 4 frozen (2024-01-19, 03-01, 03-21, 2025-06-27), $212,047 paid.
Compare: floor OFF guard 1 lost, $208,868; no guard 4 lost, $267,462. Floor ON trips earlier (floor + 2%), so it ends accounts MORE often than floor OFF loses them.
