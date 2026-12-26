# Best Plus 14 (2026-12-26)
Current Best 1-Step 12 EAs (Nasdaq 5M EMA120 trail + skip while holding) **plus NQ Box B2 and Gold Breakout QL on BTCUSD (weekdays only)** = 14 charts, 0.5% each.

- `Exness (no guard)/` - for a normal broker account (owner: Exness demo). Weekend / holiday flat ON, news guard OFF, no-opposite OFF (as simulated).
- `FTMO 1-Step/`, `FTMO 2-Step/` - guarded + no guard launchers (FTMO guard = the installed Best 1-Step rules + the BTC buy/sell stop pair counted once).

Evidence (in-sample, 2020-26): `BM Trading Robust Sets 2026-08-04/Best 1-Step Nasdaq Skip 2026-12-26/ADDON.json` (SK_ADD).
All trades: 8,163 (97.8 / month, 4.5 / day), +1,255R, PF 1.43, win 46.6%, worst drawdown 41.2R, worst day -7.2R.
FTMO 1-Step guarded: pass <=180 d 92.0%, lost 6.7%, 3-year funded median $54.2k. Without a guard on FTMO rules it is WORSE than the 12-EA profile (more funded breaches);
on a normal account there is no breach rule, but drawdowns at 0.5% per EA x 14 charts can reach ~20% (41R x 0.5%).
NQ Box B2 failed its own 2024 validation year; both additions were picked on 2020-23 data. Not installed on any terminal.
