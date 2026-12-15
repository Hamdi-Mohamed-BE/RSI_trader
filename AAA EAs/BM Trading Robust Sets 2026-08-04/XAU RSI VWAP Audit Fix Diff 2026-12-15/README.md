# XAU RSI VWAP: CoTrader audit fix H10, before vs after (2026-12-15)

Owner: "apply and show the diff in results". The fix is already in every Best 1-Step build (audit_fixes.py, 2026-12-11):
(1) the VWAP resets on the UTC day instead of the broker's day; (2) no entry if the spread is above 10% of the stop distance.
Research copy `EA/Sources/rsi/Calyx RSI VWAP Audit Diff Research.mq5` = the installed no-guard wrapper + two inputs
(InpResearchDayClock 0 = UTC day / 1 = FTMO server day UTC+2/+3 by the US DST rule of export_ftmo.py; InpResearchSpreadCap). Defaults = installed code.
Compiled 0 errors / 0 warnings. Package inputs, 0.5% of balance, $100k, 150 ms. `run.py`, `native/<run>/`, `RESULTS.json`.

Parity: EX_NEW (defaults, Exness Model 4 2019-01-01 -> 2026-12-15) = the installed package run in `Best 1-Step 13 Since 2019 2026-12-15`: 410/410 identical trades.

| Run | Prices | Day reset | Spread cap | Trades | /month | /day | Net $ | PF | Win % | Closed DD % |
|---|---|---|---|---|---|---|---|---|---|---|
| EX_NOCAP (old code) | Exness 2019-01 -> 2026-12 (M4) | UTC (= broker) | off | 412 | 4.3 | 0.20 | +5,032 | 1.08 | 69.4 | 8.97 |
| EX_NEW (fixed, installed) | Exness 2019-01 -> 2026-12 (M4) | UTC | on | 410 | 4.3 | 0.20 | +5,312 | 1.08 | 69.5 | 8.74 |
| F_OLD (old code on FTMO) | FTMO 2021-08 -> 2026-11-21 (M1) | FTMO server day | off | 294 | 4.6 | 0.21 | +9,371 | 1.21 | 70.7 | 6.66 |
| F_NEW (fixed, installed) | FTMO 2021-08 -> 2026-11-21 (M1) | UTC | on | 286 | 4.5 | 0.21 | +16,401 | 1.40 | 73.8 | 3.03 |
| F_DAYONLY | FTMO | UTC | off | 286 = F_NEW | | | | | | |
| F_CAPONLY | FTMO | FTMO server day | on | 294 = F_OLD | | | | | | |
| (Exness, same 2021-08 -> 2026-11-21 window, fixed) | Exness (M4) | UTC | on | 277 | 4.4 | 0.20 | +12,178 | 1.33 | 73.6 | 2.58 |

Findings
- On Exness (UTC server) the day fix changes nothing; the spread cap removed 2 trades (2019-05-21 02:00 and 2019-11-25 01:00 UTC longs): +$280, DD 8.97 -> 8.74%.
- On FTMO prices the day reset is what matters: only 132 of ~290 entries are the same. With the old broker-day reset 34 entries fall at 00:00 UTC
  (= the FTMO server's 02:00/03:00 day start) and the EA makes +$9.4k PF 1.21 DD 6.7% vs +$16.4k PF 1.40 DD 3.0% with the UTC reset (closer to Exness, as tested).
  Year by year (FTMO, net $): 2021 +1,525 -> +2,127; 2022 -571 -> +208; 2023 +716 -> +3,377; 2024 +4,714 -> +4,648; 2025 +436 -> +4,511; 2026 +2,552 -> +1,530.
- The spread cap never triggered on the FTMO data: Model 1 uses the spread stored in the exported M1 bars, so rollover spikes are not represented. Not evidence that FTMO spreads are fine.
- Caveats: FTMO prices from the read-only export (bars 2021-06 ->, real ticks only 2026-09-22 -> 11-20), Model 1 (disk space), commission as the custom symbol carries it;
  one EA alone, in-sample; the FTMO server clock rule is the one verified in FTMO vs Exness 2026-11-24 (clock_check lag 0).
Nothing installed or changed: the installed EAs already contain the fix.
