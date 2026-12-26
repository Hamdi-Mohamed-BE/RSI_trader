# Steady 12 (built 2026-12-25, owner: "add this profile here, do not replace current")

12 strategies on 13 charts, every chart 0.5% risk, same guard and rules as the current Best 1-Step profile:
USDJPY London, Gold Range Breakout (gold; replaced EMA3 on 2026-12-26), US100 Selective ORB V3, XAU RSI VWAP, ORB Volume Profile VC (gold), Overnight Bias ORB, Gold Breakout QL (gold), Morning Momentum,
USDJPY Gotobi, Nasdaq Efficiency Breakout, Gold Donchian Scalper, **NQ Box B2 (new)**, **Gold Breakout QL on BTCUSD (new, own magic 26122531)**. **Nasdaq 5M removed.**

| Folder | BAT | What it runs |
|---|---|---|
| FTMO 1-Step | guard / no guard | guarded: FTMO 1-Step guard as installed (2.5% open risk, shrink-to-fit, USTEC 2%, best day 4.9%), phase asked |
| FTMO 2-Step | guard / no guard | guarded: FTMO 2-Step presets of Current 12 (funded 0.4% + 3% daily reserve) |

Only change to the guard: the BTC Gold Breakout buy + sell stop pair also counts once (FTMOOcoPairMagic2), as in the simulation.
Simulated (FTMO 1-Step $100k 0.5%, every weekday start 2020-25, in-sample pick): pass <=180 d 96.5% vs current 88.5%, challenges lost 0.1% vs 9.3%, median 55 vs 47 days,
funded lost within 12 months 0% vs 42.9%; 2024-25 starts pass <=60 d 55.9% vs 70.4% (slower). 2026 path: +$51.1k vs +$77.8k (current better in 2026).
Single path from 2020: never lost an account (+$417k net on $100k) vs 3 losses (+$412k).

Weekend question (2026-12-25): FTMO's FAQ says Standard (funded) accounts must close positions before any market break > 2 h; FTMO BTCUSD bars show Saturday
breaks of 2-16 h almost every week (read-only FTMO M1 export 2021-06 -> 2026-11). So the BTC chart now has InpWeekdaysOnly=true: no BTC orders or positions on Saturday / Sunday (UTC),
in both phases; the Gold Breakout daily flat at 20:45 UTC already means it never holds overnight. Simulation with the weekend BTC trades removed: pass <=180 d 96.5%, lost 0.1%,
median 55 d, 3 y funded median $196k (unchanged); 2026 path $100k +$48.2k ($25k +$15.1k); 2020 path $100k +$415.4k, never lost.

Native parity (Firm Profiles/parity/PARITY_STEADY.json, MT5 Model 1): NQ Box B2 no-guard EX5 = the B2 research run 466/466 trades (2020 -> 2026-12-19);
BTC Gold Breakout no-guard EX5 with InpWeekdaysOnly=false = the BTC study run 1,220/1,220; with true 1,042 trades = the same run minus its 178 weekend trades, 1,042/1,042.
Not proven: native run of the guarded package (the guard refuses the tester; same as every guarded profile); NQ Box B2 failed its own 2024 validation year.
Evidence: `BM Trading Robust Sets 2026-08-04/Best Profile Search 2026-12-25/`. Builder: `_00 Live profiles/Firm Profiles/profile_steady.py` (`build.py STD`).
Not installed on any terminal.
