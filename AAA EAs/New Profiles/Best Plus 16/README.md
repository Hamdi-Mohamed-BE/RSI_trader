# Best Plus 16 (2026-12-26; was Best Plus 14 until the USDJPY addition the same day)
Current Best 1-Step 12 EAs (Nasdaq 5M EMA120 trail + skip while holding) **plus NQ Box B2, Gold Breakout QL on BTCUSD (weekdays only) and the USDJPY Range Merged EA (NYC slot + Daily slot, full risk each, 2 charts)** = 16 charts, 0.5% each.

- `Exness (no guard)/` - for a normal broker account (owner: Exness demo). Weekend / holiday flat ON, news guard OFF, no-opposite OFF (as simulated).
- `FTMO 1-Step/`, `FTMO 2-Step/` - guarded + no guard launchers (FTMO guard = the installed Best 1-Step rules + the BTC buy/sell stop pair counted once).

Evidence (in-sample, 2020-26): `BM Trading Robust Sets 2026-08-04/Best 1-Step Nasdaq Skip 2026-12-26/ADDON.json` (SK_ADD).
All trades: 8,163 (97.8 / month, 4.5 / day), +1,255R, PF 1.43, win 46.6%, worst drawdown 41.2R, worst day -7.2R.
FTMO 1-Step guarded: pass <=180 d 92.0%, lost 6.7%, 3-year funded median $54.2k. Without a guard on FTMO rules it is WORSE than the 12-EA profile (more funded breaches);
on a normal account there is no breach rule; drawdowns at 0.5% per chart can reach ~20% or more.
The two USDJPY charts were added on owner request after the simulation above; their effect: `Best 1-Step Nasdaq Skip 2026-12-26/ADDON16.json`.
NQ Box B2 failed its own 2024 validation year; both additions were picked on 2020-23 data. Not installed on any terminal.

## 2026-12-30 update (owner: "update 16 profile to have all eas that made 30R+ only")
Roster = every EA of the current profiles with >= 30R on FTMO prices 2022-01 -> 2026-12 (each alone, 0.5% = 1R; `BM Trading Robust Sets 2026-08-04/All EAs Ranked 2026-12-30/RANK.json`).
Removed: ORB VP Volume Confirmed (+26.7R). Added: Gold Range Breakout (+75.9R), NQ Box A1 (+138.7R), Noise Band Nasdaq (+88.1R), Relative Strength (+68.0R).
= 18 charts (name kept): Nasdaq 5M, USDJPY London, EMA3, Overnight Bias ORB, Gold Breakout QL, Morning Momentum, Gotobi, Nasdaq Efficiency Breakout, Donchian,
Gold NightFollow B, Gold Range Breakout, NQ Box B2, BTC Prior Day Breakout (long only), NQ Box A1, Noise Band, Relative Strength, USDJPY Breakout NYC, USDJPY Breakout Daily.
UK100 Monday dip (+29.7R) stays out. Version FIRM-BESTPLUS16-20261230-30R18. New EX5s / SETs are exact copies of the tested Packages/Aggressive (NQ A1, Noise Band) and
Packages/ProfileB (Relative Strength) no-guard files and the Best 1-Step no-guard Gold Range Breakout. This 18-chart roster has NOT been profile-simulated yet
(the per-EA results are standalone; the sims above are for the older rosters).


## 2026-12-31 BTC chart swap (owner)
The BTC chart is now the **BTC Prior Day Breakout, long only** (buy stop at the previous UTC day's high, stop at that day's midpoint, no target, out 23:00 UTC, Mon-Fri; magic 26123103)
instead of Gold Breakout QL on BTCUSD, in every Best Plus 16 build (Exness no guard, FTMO 1-Step and 2-Step). Evidence: `BM Trading Robust Sets 2026-08-04/BTC Day Trade Search 2026-12-31/`
(native FTMO BTC 2020-2026: 884 trades +165.6R PF 1.38 DD 23.0R), `BTC Prior Day Breakout Optimization 2026-12-31/` (no better version found) and `Best Plus 16 Add BTC Breakout 2026-12-31/`
(FTMO 2-Step $25k 0.25%: 12-month paid median $17,432 vs $16,792; FTMO 1-Step one-click: $10,453 vs $13,699 = WORSE, applied on owner request). Guarded: real buy stop checked by the guard at placement and every tick.
Faster-menu stats and older sims still describe the previous BTC chart.
