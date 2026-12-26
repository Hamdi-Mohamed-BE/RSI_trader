# Best 1-Step (BEST1STEP-20261118)

Owner 2026-11-11. Core 9 + Overnight Bias ORB + Gold Band Wave = 11 EAs (Nasdaq 5M REPLACE DI OFF, USDJPY London DI ON, 3 Way Gold breakout only,
Sell Nasdaq 15min, EMA3, ORB VP Volume Confirmed, XAU Squeeze, US100 Selective ORB V3 0.5R, XAU RSI VWAP, Overnight Bias ORB, Gold Band Wave).

- `Best 1-Step - FTMO 1-Step guard.bat` -> `1-Step/` (ftmo 1_step guard, state key B1O, default 0.5% risk = tested best).
- `Best 1-Step - no guard.bat` -> `../Packages/Best1Step` (no guard; the already compiled Core 9 / P4 no-guard EX5s).
- `build.py` regenerates both (`python build.py installer` = installer only).

Evidence: `../../Best 1-Step Search 2026-11-11/REPORT.md`. FTMO 1-Step $100k MC: guard 0.5% pass within 60 / 90 / 180 days 35 / 57 / 78%, 0% breach;
no guard 0.5% 46 / 68 / 90%, 7.4% breach. 60% within 60 days is NOT reached. In-sample, selection-biased.

Checks 2026-11-11: 11 guarded wrappers 0 errors / 0 warnings; both BATs -ValidateOnly PASS; source packages unchanged (asserted).
Not done: native parity of the new guarded wrappers (guard refuses the tester; members are the same sources as Core 9 / P4, whose parity passed), any install, push.
Sell Nasdaq (guarded) holds its stop in the EA and sells at market. Gold Band Wave / EMA3 use H4 bars: non-UTC brokers (FTMO UTC+2/+3) give different bars.

## 2026-11-11 changes
- Sell Nasdaq 15min removed (owner). UK100 Monday dip added (owner): FTSE Three Setup Raw 2026-10-27 S2, unchanged rules, UK100 H1; asserted edits only for the live broker
  clock, the unused governor input and (no guard) RiskSupport sizing. Installers map UK100 / UK100.cash / FTSE100 / UKX / GBR100. 11 EAs in both BATs, -ValidateOnly PASS.
- Parity: no-guard UK100 wrapper = raw EA, 183 / 183 identical trades (native Model 4, 2019-08 -> 2026-09-28; UK100 Monday Dip QuantLab Check 2026-11-11/PARITY_B1.json).
  The guarded wrapper has no native run (the guard refuses the tester).
- FTMO simulation with the Monday dip (Best 1-Step UK100 Monday 2026-11-11): 1-Step guard 0.5% pass <=60/90/180 d 30/53/81%, median 74 d; funded guard $2,669/month.
- LATER 2026-11-11 (owner: "update the profile now with the new approved EAs"): Best 1-Step = 7 EAs: Nasdaq 5M (REPLACE, DI OFF), Overnight Bias ORB, EMA3, Gold Band Wave,
  ORB VP Volume Confirmed, XAU RSI VWAP, UK100 Monday dip. Removed USDJPY London, 3 Way Gold, XAU Squeeze, US100 Selective ORB V3. Chosen on the last two months
  (hindsight selection); over all years 2021-26 the 7 made +258R PF 1.22 vs the 11's +419R PF 1.29 (Best 1-Step Seven 2026-11-11). Both BATs pass -UsdJpyDIFilter OFF; -ValidateOnly PASS.
- FINAL 2026-11-11 (owner: "keep all 11 ... just remove sell nasdaq" + "make the bat ask me one by one"): the package holds all 11 EAs (Core 9 without Sell Nasdaq = 8,
  + Overnight Bias ORB, Gold Band Wave, UK100 Monday dip). Both installers ask for EACH EA (Enter = install; Select-CalyxEntries, `_00 Live profiles/Calyx-SelectEAs.ps1`,
  dot-sourced via Calyx-InstallChoices.ps1, inline in the no-guard installer); `-SkipEAs slug1,slug2` skips without asking. Integrity checks cover all 11; symbols, charts and
  load checks only the chosen ones (a broker without UK100 works if UK100 is skipped). The 7-EA builder is kept as build.seven.py (not used). A smaller set is untested.


## 2026-11-17 change (owner: "keep EMA3 and RSI VWAP, remove Gold Band Wave and XAU Squeeze Momentum")
- Package = 9 EAs: Nasdaq 5M (REPLACE, DI OFF), USDJPY London (DI ON), 3 Way Gold breakout, EMA3, US100 Selective ORB V3 (0.5R), XAU RSI VWAP,
  ORB VP Volume Confirmed, Overnight Bias ORB, UK100 Monday dip. Version BEST1STEP-20261117. Builder backup: build.before-nine.py.
- Rebuilt with build.py (9 guarded wrappers 0/0 compiled, no-guard package copied + UK100 wrapper compiled), weekend-flat helper re-added
  (Calyx Weekend Flat/wire_weekendflat.py patch_b), both BATs -ValidateOnly PASS. Still asks for each EA. Not installed on any terminal; not pushed.
- The no-opposite-trade rule (needed at FundingPips) is NOT in these EAs.
- Evidence: Multi Firm Funded 2026-11-17 (Addendum 3). Gold EAs picked on the last 12 months (hindsight).

## 2026-11-17 no-opposite rule (owner: "build the no opposite trade rule into the EAs and add to profile along side with weekend hold")
- Both installers ask: "No opposite trades on the same symbol? ON or OFF [OFF]" (-NoOpposite ON|OFF), next to the weekend-flat question.
  ON = no new entry / pending order against an open opposite position on the same symbol (FundingPips hedging rule); OFF = tested behaviour.
- No guard: all 9 wrappers recompiled from their package sources with the Calyx No Opposite shim (`../Calyx No Opposite/`). They are now named
  `Calyx Best1Step - <ea>.ex5`, and Package.json keeps the tested EX5 name + sha per entry. Guarded: the check runs inside the FTMO 1-Step guard lock.
- Every set has InpCalyxNoOpposite=false. 18 EAs compiled 0/0; weekend-flat helper re-added; both BATs -ValidateOnly PASS.
  The native harness passed 11/11 checks with the rule ON and 11/11 with it OFF. Wrapper parity: `../Calyx No Opposite/parity/PARITY.json`.
- Builder backup before this change: build.before-noopposite.py.

## 2026-11-18 "best perfect profile" (owner: "update the best profile to respect this and respect all the trading rules check inbox responses")
- 10 EAs: the 9 above + **Asia Breakout** (AAA Final engine, XAUUSD H1, market entries only, Full EA inputs, magic 290729). Builder backup: build.before-ten.py.
- **Nasdaq 5M at 0.75x** the chosen risk (`-NasdaqRiskFactor`, default 0.75, range (0, 1]). Guarded: new guard input `FTMOEntryRiskFactor` (Nasdaq chart only) scales the
  per-entry cap; total / symbol caps unchanged. No guard: InpPortfolioPercent (or the fixed USD) x0.75 on the Nasdaq chart.
- **News guard** (`../Calyx News Guard/`): question `OFF / 2 / 5` (`-NewsGuard`); guarded default Funded = 2, Challenge = OFF; no guard default 5. ON adds the helper
  chart, downloads the calendar and sets `InpCalyxNewsBlock=true` on every EA (entries refused while the guard blocks the symbol).
- Firm rules behind it (email replies): FTMO funded Standard 2 min news + flat before weekends (weekend-flat ON), challenges exempt; The5ers 2 min; FundingPips 5 min
  soft breach + no hedging (no-opposite ON); FTMO $400k per client AND per strategy; no copying the same trades into opposite directions across accounts.
- Checks: 20 wrappers compiled 0/0; weekend flat re-added; both BATs -ValidateOnly PASS; installer sandbox test 25/25 (news question, Nasdaq 0.375% / $75 at
  0.5% / $100, Asia inputs, chart writer, calendar download to a redirected APPDATA, guarded per-chart inputs, guard text). Native parity: `parity/PARITY.json`.
- Evidence for the list (Best 1-Step Add Gold 2026-11-18/FINAL_PICK.json, no-guard multi-firm engine, in-sample, hindsight-selected): FTMO 1-Step 0.75% first-try 93.1%,
  median 59 d; FTMO 2-Step / The5ers 0.75% 95.4%, 89 d; FundingPips Standard 0.75% 96.2%, 79 d. Weekend / holiday flat was applied;
  news closes were NOT simulated, so the real effect of the news guard is not measured. Not installed; not pushed.

## 2026-11-18 all-in-one setup (owner: "one script file that will apply all these extra stuff")
`Setup Best 1-Step (all in one).bat` (-> Setup-Best1Step.ps1): pick the account type 1-7 (FTMO 1-Step challenge / funded, FTMO 2-Step challenge / funded,
The5ers, FundingPips, custom). It downloads the news calendar, creates / refreshes the daily task "Calyx News Calendar" (06:00, asked), then runs the right
installer with risk / weekend flat / no-opposite / news guard / Nasdaq / DI / caps answers filled in. Still asked: each EA (Enter = install) and the installer's
typed confirmation. `-Type N -ValidateOnly` PASS for types 1-6. Not run on a terminal.

## 2026-11-19 Nasdaq 5M factor is now ASKED (owner: "make it ask me what to use for it")
Both installers ask: 1 = 0.75x (recommended, Enter), 2 = 1.00x (full), 3 = 0.50x, or a typed factor 0.05-1. `-NasdaqRiskFactor <f>` skips the question;
-ValidateOnly / no-prompt runs use 0.75. The all-in-one setup no longer forces 0.75 (the installer asks). Builder backup build.before-nasdaqask.py,
setup backup Setup-Best1Step.before-nasdaqask.ps1. Rebuilt (20 wrappers 0/0), weekend flat re-added, both BATs + setup types 1-6 -ValidateOnly PASS,
question tested with typed answers on both installers (Enter/1/2/3/0.6/invalid/no-prompt/param) PASS. Not installed; not pushed.

## 2026-11-20 `Ready for FTMO.bat` (owner: one file, 0.75% risk, DI off, all FTMO rules, "just run it on the account")
`Ready for FTMO.bat` -> `Ready-For-FTMO.ps1` -> the FTMO 1-Step guarded installer, non-interactive, all 10 EAs. Fixed: risk 0.75% (challenge), Nasdaq 5M x0.75,
Nasdaq DI OFF, USDJPY DI ON (tested), Nasdaq stop ATR6, caps 4.5x / 3x, weekend flat ON, no-opposite OFF, news guard Challenge OFF / Funded +-2 min, news
calendar now + daily task "Calyx News Calendar" (refreshed silently; a funded install stops if the calendar download fails). Asks: Challenge or Funded;
on Funded also the risk per trade (Enter = 0.5%, 0.1-1.5; `-FundedRisk x` skips it); then the installer's typed confirmation. -ValidateOnly PASS for
Challenge / Funded / -FundedRisk 0.6; risk question tested (Enter, 0.75, 0.3, rejects 2 / abc, param skip, challenge no question). Not installed; not pushed.

## 2026-11-25 minimum-lot fallback (owner: EMA3 trade skipped on the $10k FTMO account but taken on Exness)
- Cause: on 2026-11-24 EMA3 sold XAUUSD with a ~109-point stop. 0.01 lot = ~$109 risk; the guard budget was 0.75% of $10k = $75, so the FTMO 1-Step guard
  rounded the lot DOWN to 0 and rejected it ("minimum lot exceeds budget"). EMA3's own sizing rounds UP, so the order did reach the guard. Exness ($108k) sized 0.08 lot.
- New guard input `FTMOMinLotMaxMultiple` (default 0.0 = skip, the old rule): when even the broker minimum lot risks more than the budget, the guard trades the
  minimum lot if its risk is at most this x the per-entry cap. Every other guard check still applies to the larger risk (total / symbol open-risk caps, daily
  reserve, floor buffer, margin cap, entries / losses per day). The journal prints "FTMO 1-Step: minimum lot 0.01 used, risk ... vs budget ...".
- Installer question `-MinLot OFF / 2 / 3` (Enter = 2). Ready for FTMO passes `-MinLot 2`. -ValidateOnly / non-interactive = OFF.
- build.py patch (guard_text + installer); `python build.py guarded` rebuilds only the guarded package + installers. 10 wrappers 0 errors / 0 warnings;
  guarded, no-guard, Ready for FTMO and all-in-one -ValidateOnly PASS; question tested with typed answers. Backups: build.before-minlot.py,
  Ready-For-FTMO.before-minlot.ps1, before-minlot/1-Step/. No native guard test (the guard refuses the tester). Backtests / FTMO sims were run without it.
- 2026-11-25 later (owner: "apply 0.75% + minimum lot up to 3x"): default is now 3x (installer Enter = 3; Ready for FTMO passes `-MinLot 3`); challenge risk stays 0.75%.
  Sim ($10k FTMO 1-Step 0.75%, INPUTS_N75, no guard, `FTMO vs Exness 2026-11-24/minlot.py`): skip 93.2% first try / 61 d, 2x 93.5% / 61 d, 3x 93.4% / 60 d (4 gold
  trades skipped in 5 y), raising every trade to 1% 54.9%.

## 2026-11-25 Fix Python for MT5.bat
If an installer stops at "Account preflight failed" with "Failed to import encodings module": run `Fix Python for MT5.bat` (Fix-PythonForMT5.ps1). It removes a stale PYTHONHOME / PYTHONPATH, finds or installs Python 3.12 (winget, else the signed python.org installer), installs the MetaTrader5 package and checks `import encodings, MetaTrader5`. Asks before each change; `-CheckOnly` reports only. The guarded installer also skips broken Pythons by itself (Find-CalyxPython).

## 2026-12-03 Gold Breakout QL (version A) added (owner: "add A to the best 1-step profile then") - BEST1STEP-20261203, 11 EAs
- EA: `../../Gold Breakout QL Optimization 2026-12-03/EA/Gold Breakout QL v120.mq5`, XAUUSD M30, magic 26120301, long only, frozen pick A: stop order at the
  300-bar high, direction filter 288 bars, D1 SMA20 trend, stop 5 ATR, 2.5 ATR trail from entry, target 12.5 ATR (2.5R), new orders 01-20 UTC, flat 20:45 UTC, max 3 a day.
- v1.20 = tested v1.10 + live fixes: hours / flat / day count in UTC on any broker clock (FTMO UTC+2/+3); D1 trend built from UTC days of chart bars on a non-UTC
  broker; `InpVirtualStop` (guarded build = true: the level is held in the EA and the entry is a market order, because the guard refuses pending orders).
- Native Model 4 parity, 3y 2023-11-28 -> 2026-11-28, $100k 1% (`Gold Breakout QL Optimization 2026-12-03/V120_PARITY.json`): v1.20 defaults = v1.10 290/290 identical;
  D1-from-bars identical; virtual stop 292 trades, 100% same hour + side, +27.6% vs +29.4%. No-guard wrapper (RiskSupport + CNO) = v1.20 290/290 identical, news switch
  ON without the helper identical (`parity/PARITY_GBQL.json`). The guarded wrapper has no native run (the guard refuses the tester).
- Builder backup build.before-eleven.py; Ready-For-FTMO / Setup backups *.before-eleven.ps1 (text "10 EAs" -> "11 EAs" only).
- Checks: 22 wrappers 0 errors / 0 warnings; weekend-flat helper re-added (no guard); -ValidateOnly PASS for both BATs, Ready for FTMO (Challenge / Funded) and setup types 1-6.
- Evidence (`../../Best 1-Step Add Gold Breakout 2026-12-03/RESULTS.json`, no guard, multi-firm engine, in-sample, A selected on 2019-2024): FTMO 1-Step 0.75% first try
  93.1% -> 91.4%, median 59 -> 54 d, $4,090 -> $4,427 / month; +0.05R cost 66.0 -> 61.6%. FTMO 2-Step 0.75% 95.4 -> 96.7%; FundingPips Standard 96.2 -> 97.3%.
- Limitation: the no-guard build keeps the real buy stop; when the market is closed (holiday early closes) the EA retries the cancel each tick until it reopens
  (tester journal: 17k failed cancels in 3 y, same in the tested EA; no trade effect). D1 trend on a non-UTC broker uses UTC days rebuilt from M30 bars (tester-identical on UTC).
- Not installed on any terminal; not pushed.

## 2026-12-04 Gold Breakout QL v1.21: no more cancel + re-create every 30 min (owner) - BEST1STEP-20261204
- Problem (live, no-guard build): every M30 bar the EA recomputed the stop from the latest ATR, so SL and lots moved slightly, and it deleted and placed the same
  buy stop again. Tester journal, 3 y: 24,466 cancels = 17,460 same price with new lots + 6,822 same price and lots (SL / TP only) + 183 level changes.
- v1.21 (`../../Gold Breakout QL Optimization 2026-12-03/EA/Gold Breakout QL v121.mq5`), input `InpSameLevel` (profile = 2):
  0 = v1.20; 1 = keep the order and its lots, move SL / TP in place; **2 = keep the order exactly as placed** (lots / SL / TP from the bar it was placed on).
  A new order is placed only when the breakout level changes (or at the next day / after a fill). Nothing is sent when nothing changed.
- Native Model 4 (`V121_PARITY.json`, $100k 1%, PICK inputs):

| Version | 3 y trades | 3 y net | PF | 2019-26 trades (/month, /day) | 2019-26 net | PF | closed DD | buy-stop cancels 3 y / 2019-26 |
|---|---|---|---|---|---|---|---|---|
| v1.20 (tested) | 290 | +$29,355 | 1.62 | 637 (6.7, 0.31) | +$94,061 | 1.71 | $5,924 | 24,466 / 62,088 |
| v1.21 mode 0 | 290 | +$29,357 | 1.62 | - | - | - | - | same as v1.20 (one trade's swap differs by $2.46: tester swap rate changed) |
| v1.21 mode 1 | 290 | +$37,416 | 1.70 | 637 | +$129,859 | 1.80 | $6,754 | 950 / 2,642 (+ 23,536 / 59,526 modifies) |
| **v1.21 mode 2** | 291 | +$36,686 | 1.69 | 641 (6.8, 0.31) | +$124,207 | 1.78 | $6,636 | **948 / 2,638, 0 modifies** |

  Mode 2 enters on the same bars (99.7% same hour) and risks about the same at entry (median $1,127 vs $1,095 on $100k). It earns more because the lots / stop / target
  come from the bar the order was first placed, not the last bar before the fill (ATR usually rises while the order waits). Every year 2019-2026 is higher than
  v1.20 (dev / val / OOS +$63.9k / +$20.8k / +$39.5k vs +$49.8k / +$14.8k / +$29.4k). This is an observed side effect of the fix, not a new optimisation; the FTMO
  profile sims used v1.20. Mode 1 rejected: it keeps the early lots but widens the stop, so the risk per trade creeps above target.
- Guarded build: virtual stop (no broker order), unaffected by InpSameLevel; recompiled from v1.21 anyway. Builder backup build.before-gbql121.py.
- Checks: 22 wrappers 0 errors / 0 warnings; weekend-flat helper re-added (no guard); -ValidateOnly PASS for both BATs and Ready for FTMO (Challenge / Funded).
  Package parity (`parity/PARITY_GBQL.json`): no-guard wrapper = v1.21 mode 2, 291 / 291 identical, news switch identical; v1.20 parity kept (PARITY_GBQL_v120.json, native-v120/).
- To use it on a running terminal: re-run the BAT (it needs a flat account and restarts MT5 into a new profile). Not installed; not pushed.

## 2026-12-04 (later) Morning Momentum + "keep trading" guard - BEST1STEP-20261204B (owner: "do all")
- 12 EAs: + Morning Momentum (Twin Continuation Raw 2026-12-04 MOM, USTEC M10, magic 26120401 / trades 26120402). Asserted edits only: live broker clock,
  unused governor input, restart-safe "already traded today" check, (no guard) RiskSupport sizing. Parity: no-guard wrapper = raw research EX5, 34 / 34 identical
  trades, news guard ON identical (`parity/PARITY_MOM.json`, native Model 4 2025-11-28 -> 2026-11-28).
- Guard inputs: `FTMO1FloorStop` (default true = old rule; false = entries continue down to the FTMO floor, "it's okay to lose the account"; the 2.5% daily
  reserve / latch and the breach latch stay) and `FTMOAcceptWithdrawals` (true: an FTMO reward withdrawal re-bases the trailing high-water mark and is left out of
  the daily loss, so the guard keeps trading after a payout on the same login; deposits still fail closed). Installer: `-FloorStop ON|OFF`, `-MinLot` now accepts 1.5.
- `Ready for FTMO.bat`: challenge 0.5% (was 0.75%), funded asks (Enter 0.5%), Nasdaq 5M factor 1 (same 0.5% as every EA), minimum lot when it risks <= 1.5x
  (0.75%) else skip, floor stop OFF. Open trades are left untouched at install. All three Best 1-Step BATs -ValidateOnly PASS; 24 wrappers 0 / 0.
- Evidence: `../../Best 1-Step Add Morning Momentum 2026-12-04/` (guard2.py; F1P-NEWNF-0.50 = as built: FTMO 1-Step $100k MC pass <= 60 / 90 / 180 d 43 / 67 / 92%,
  median 65 d, 2.6% lose the account (dev 2021-23 history 12.9%); floor ON 87%, 0% breach, 12% stuck). Funded part of guard2 not finished.
  Last two months on FTMO prices: `../../Best 1-Step FTMO Two Months 2026-12-04/` (REPLAY_2M.json): challenge passed 2026-11-10, funded mode 123 trades, win 56.1%,
  RR 1.58, +44.2R; 12 guard blocks (5 EMA3 minimum lot > 1.5x on $10k, 4 projected daily loss, 2 x 3 s, 1 open-risk cap). Not installed on any terminal.

## 2026-12-08 USDJPY Gotobi added - BEST1STEP-20261208, 13 EAs (owner: "add the best version to profile" + "push the new changes and apply everything")
- EA: `../../USDJPY Gotobi PLB Raw 2026-12-08/EA/USDJPY Gotobi PLB Research EA.mq5` MAIN (InpStrategy=1), USDJPY M1 chart, magic 26120801: sell at 00:55 UTC on
  Gotobi days (date table `GotobiDates.mqh`, ends 2027-12-30; the EA prints a warning after that), 12-pip stop, no target, close 01:30 UTC. Risk 0.5% like every EA.
- Asserted edits only (build.py gt_text): live broker clock, restart-safe one trade per UTC day (history check), unused governor input, end-of-table warning,
  (no guard) RiskSupport budget + No Opposite shim. Guarded: market sell through the FTMO 1-Step guard.
- Native parity (`parity/PARITY_GOTOBI.json`, Model 4, Exness USDJPY real ticks 2026-01-02 -> 2026-11-28, $10k 0.5%): no-guard wrapper = research EX5, 65 / 65
  identical trades (+$325.83, PF 1.33); news guard ON identical. Exness prices: +1.63 pips / trade, win 50.8%, vs Dukascopy +1.58 pips on the same 65 days.
- 26 wrappers 0 errors / 0 warnings; weekend flat re-added; all Best 1-Step BATs + Ready for FTMO + Setup -ValidateOnly PASS. Backups: build.before-gotobi.py,
  Ready-For-FTMO.before-gotobi.ps1, before-gotobi/.
- Evidence: `../../Best 1-Step Add Gotobi 2026-12-08/README.md` (guarded FTMO 1-Step 0.5% MC pass <= 60 / 180 d 48.8 / 94.8% vs 42.6 / 92.3%, lost 2.6% both,
  median 59 vs 65 d; funded $4,047 vs $3,597 / month, 3 y $133.4k vs $119.6k). In-sample; FTMO commission assumed. Not installed on any terminal.

## 2026-12-08 (later) Account state NEW / CONTINUE (research plan A5)
- Problem: every install re-based the guard on today's balance. A mid-challenge re-install (example: size $10k, FTMO's highest end-of-day balance $10,450,
  balance $10,300) put the guard floor at $9,270 (10,300 - 10%) while FTMO's floor is $9,450, and the target at $11,330 instead of $11,000.
- Guard inputs (0 = old behaviour, built SETs = 0): `FTMOInitialBalance` (firm account size; max loss, daily loss, buffer / reserve, target, best-day rule and
  best-day cap use it), `FTMO1HighWaterSeed` (FTMO's highest end-of-day balance so far), `FTMO1BestDaySeed` (best day so far). Per-trade risk still uses the
  install balance.
- Installer question: NEW (Enter, old behaviour) or CONTINUE (account size, highest EOD balance [Enter = max(size, balance)], best day [Enter = 0]); refuses
  a high-water mark below the size and a balance already at / below FTMO's floor. Params: `-AccountState NEW|CONTINUE -FirmAccountSize -FirmHighWater -FirmBestDay`.
  `Ready for FTMO.bat` asks it too (1 = NEW, 2 = CONTINUE) and passes the numbers.
- Checks: 13 guarded wrappers 0 / 0; question tested with typed answers (8 cases incl. the two refusals); all Best 1-Step BATs -ValidateOnly PASS.
  Not natively testable (the guard refuses the tester). Other FTMO 1-Step profiles (ftmo 1_step, Core 9, P4) still re-base on today's balance. Backup build.before-firmstate.py.

## 2026-12-08: no guard always trades (minimum-lot fallback)
Owner: "no guard should run the trade no matter what".
- **Before:** in the no-guard package, Gold Breakout QL and USDJPY Gotobi skipped a trade when the budget was smaller than the broker minimum lot. The other 11 EAs already rounded UP to the minimum lot.
- **Now:** both trade the minimum lot. The journal prints the budget and the real risk of that lot (e.g. "trading the minimum lot (risk 43.55)").
  - On a small account the real risk can be many times the chosen %. Example: $100 account, 0.5% = $0.50 budget, GBQL at 0.01 lot risks about $45.
- **Still stops a trade:** a margin / broker reject, a zero budget (binding or currency check failed).
- **Build:** `python build.py noguard` (new mode: no-guard package only; guarded package untouched). Edits in `gb_text` / `gt_text`. Weekend flat re-added. 13 wrappers 0/0, `Best 1-Step - no guard.bat -ValidateOnly` PASS.
  - Backups: `build.before-minlotng.py`, `before-minlotng-Packages-Best1Step/`.
- **Native test** (`parity/minlot_test.py` -> `parity/MINLOT.json`, Model 4, Exness):
  - Gotobi $10k 2026: 65/65 trades identical to the earlier package (normal path unchanged).
  - Gotobi $100: 65 trades, all 0.01 lot (old build: 0).
  - GBQL $100 2026-08-28 -> 11-28: 0.01-lot buy stops placed on 7 days, 1 filled (gold fell; GBQL A is long only).
- Not installed; not pushed.

## 2026-12-11 CoTrader audit fixes (owner: "do his changes as he says" + "finish everything in one go")
Audit: `../../Best 1-Step Audit Response 2026-12-11/` (PDF + annexes + fix plan). Evidence of the fixes: `../../Best 1-Step Audit Fixes 2026-12-11/` (RESULTS.md).
Code: `audit_fixes.py` (asserted, idempotent patches loaded by build.py), backups `*.before-audit.*`, `before-audit-1-Step/`, `before-audit-Packages-Best1Step/`.
- C1 guarded sizing: `src_75fa4ea168c0.mqh` returned 10000/equity (every account sized as $10k). Fixed; native check `parity/C1_CHECK.json` ($100k: $457-499 per trade, was $76-114).
- C2 Asia Breakout REMOVED: on its documented UTC session (tester clock mode 0) 5y -9.8% PF 0.91, 171 trades (was +46.2% PF 1.33 on the 2-3 h late session). EMA3 re-run on mode 0: 208 trades, +64.6% (unchanged). 13 EAs.
- C3 report stream: Nasdaq 5M results were x4/3. Report now uses the simulation stream; `Profile Book/build_book.py` fails if any EA's median stop-out is outside -1.05..-0.98R
  (Gotobi passes on its gross -1.00R; the extra -0.06R is the FTMO commission on a 12-pip stop).
- Guard: H1 daily anchor = Prague-midnight balance from deal history (also on the install day); H3 only a funded-phase withdrawal that leaves balance >= account size re-bases the floor
  (optional `FTMORewardComment`), anything else alerts + stops entries; H4 closes / SL moves / removals skip the account check, lock (retried 1.5 s, then go anyway),
  request budget; failed-close retry 1 s (was 60 s); strategy management runs even when the account check fails; H5 entries retry the lock up to 12 s and wait out the 3 s
  reconciliation instead of being dropped, failed entry waits 5 s for that EA only (was 60 s account-wide), requote re-sent within 10% of the stop distance;
  H6 blocked entries push an alert (once per reason per day); H7 every latch alerts, UNCERTAIN resolves automatically after 30 s connected, the breach latch is per install.
- Installer: H2 NEW refused when the deal history has trades; CONTINUE defaults (size, highest EOD balance, best day) rebuilt read-only from the history (`probe_account.py`);
  H8 Relative Strength skipped in the challenge phase, final roster printed.
- EAs: H9 3 Way Gold rebuilds the initial stop from the entry order and the partial flag from the deal history after a restart; H10 XAU RSI VWAP resets on the UTC day
  (live offset; 0 in the tester) + spread cap 10% of the stop; H12 live server offset rounded to 15 min in the AAA engine copies. H11 (GBQL virtual stop) already replaced by real stop orders 2026-12-09.
- Checks: 26 wrappers 0 errors / 0 warnings; all Best 1-Step BATs -ValidateOnly PASS; no-guard EMA3 / RSI VWAP / 3WG old vs new 5y native identical (`parity/AUDIT_PARITY.json`);
  guard test copies in the tester (`parity/AUDIT_GUARD_CHECK.json`); H2 function + history rebuild tested on fixtures. The guard still cannot run in the tester unmodified; restart / live-only paths untested natively.

## 2026-12-15: Nasdaq DI ON default + add-on screen
- Nasdaq 5M DI filter now defaults to ON in every installer (guarded prompt "[ON]", no-guard prompt "[ON]", Ready for FTMO and Setup pass ON). Only the default
  changed: no EA, SET content or roster change; the DI question is still asked. Backups `*.before-dion.*`. All 4 BATs -ValidateOnly PASS.
- Evidence (in-sample replay, FTMO 1-Step $100k 0.5%): guarded challenge pass <= 180 d 92.6% -> 93.5%, lost 6.0% -> 4.7%; funded 3-year median $98.0k -> $122.2k,
  lost by 36 m 68.0% -> 58.8%. `../../Best 1-Step Nasdaq DI ON 2026-12-14/`.
- Roster screen (`../../Best 1-Step Add Candidates 2026-12-14/RESULTS.md`): Selective ORB V3 adds nothing; best candidate set = DI ON + 3WG momentum, XAU Squeeze,
  Month-End Flow, FOMC gold (+ ORB VP). NOT built. Live charts keep their old DI setting until the installer is re-run.

## 2026-12-15 Relative Strength removed (owner: "remove RS from profile totally") - BEST1STEP-20261215-12EA, 12 EAs
- Roster (both phases, both builds): Nasdaq 5M (DI default ON), USDJPY London, 3 Way Gold breakout, EMA3, US100 Selective ORB V3, XAU RSI VWAP, ORB VP Volume Confirmed,
  Overnight Bias ORB, Gold Breakout QL (Together), Morning Momentum, USDJPY Gotobi, Nasdaq Efficiency Breakout.
- Why (since-2019 data, guarded FTMO 1-Step $100k 0.5%, `../../Best 1-Step 13 Since 2019 2026-12-15/`): challenge unchanged (RS was funded-only); funded Monte Carlo
  3-year median $84.7k without RS vs $61.4k with, lost within 12 months 31.1% vs 39.9%, same $3,868/month while alive. In-sample.
- build.py: RS_NEW = [] (12-EA assert); full rebuild (`python build.py`); weekend flat re-added (wire_weekendflat.patch_b). Texts in both BATs, Ready for FTMO and the
  guarded installer banner updated. Backups: build.before-nors.py, Ready-For-FTMO.before-nors.ps1, *.before-nors.bat, before-nors-1-Step/, before-nors-Packages-Best1Step/.
- Checks: all four Best 1-Step BATs -ValidateOnly PASS (12 EAs). Native parity of every recompiled no-guard EA vs the since-2019 runs: `parity/PARITY_NORS.json`.
- The RS research source / rules page / evidence stay on disk. The H8 challenge filter in the guarded installer is now a no-op. Live charts keep RS until the BAT is re-run.

## 2026-12-20 clear order comments (owner: "all should use clear comments")
- `clear_comments.py` (hooked in build.py): each EA's orders carry a plain name, e.g. "Nasdaq 5M Momentum", "Gold Channel Breakout", "USDJPY London Momentum",
  "Gold 3-Way Breakout", "Gold EMA3 Trend", "Nasdaq ORB Selective", "Gold RSI VWAP", "Gold ORB Volume", "Nasdaq Overnight Bias ORB", "Nasdaq Morning Momentum",
  "USDJPY Gotobi Day", "Nasdaq Efficiency Breakout". Only the build-folder copies of the send functions change. Presentation only: no EA reads its comments.
- Checks: no-guard parity `parity/PARITY_COMMENTS.json` (12 / 12 identical trades Sep -> Dec 2026, new comments); all Best 1-Step BATs -ValidateOnly PASS.

## 2026-12-21 NO GUARD only: USDJPY range merged EA in, XAU RSI VWAP out (owner: "let's add Merged as build" + "do it and push it to github")
- `Best 1-Step - no guard.bat` (Exness) = 12 EAs: the guarded roster minus XAU RSI VWAP plus **USDJPY Range Breakout (NYC + Daily)**, one chart (USDJPY M1), magics
  26122007 (slot "USDJPY Breakout NYC": NY 20:00-23:00 M1 range, stops at 23:00 NY, out 11:00 NY) and 26122008 (slot "USDJPY Breakout Daily": Bucharest 00:00-06:00 H1 range,
  stops 06:00, out 21:00). Each slot risks half the chosen risk (InpSlotRiskFactor 0.5), so the EA risks one EA's worth when both trade.
- The guarded FTMO BATs (`Best 1-Step - FTMO 1-Step guard.bat`, `Ready for FTMO.bat`, setup) are UNCHANGED (12 EAs with RSI VWAP): the merged EA made the guarded FTMO sims worse.
- Live edits (`merged_ng.py`, tester path unchanged): broker clock, restart-safe exit time + no double placement, RiskSupport budget x slot factor, minimum-lot fallback.
- Evidence: merged EA = separate G7 / G8 EAs (`../../USDJPY Range Breakouts Raw 2026-12-20/PARITY_MERGED.json`); wrapper = research EA (`parity/PARITY_MERGED_NG.json`);
  profile (`../../Best 1-Step USDJPY Merged 2026-12-20/`, MRSING vs CURNG, in-sample 2019-07 -> 2026-12): +1,179R vs +984R, PF 1.34 vs 1.35, closed DD 37.5R vs 41.9R,
  worst day -6.7R vs -5.8R, 116 vs 81 trades / month.
- Build: `python build.py noguard` (+ weekend flat re-added). Backups: build.before-mergedng.py, before-mergedng-Packages-Best1Step/. `-ValidateOnly` PASS.
- Live charts keep the old roster until the no-guard BAT is re-run (the old XAU RSI VWAP chart is then removed by the new profile; any open RSI VWAP trade loses its EA management).

## 2026-12-21 (later) GUARDED too: same 12-EA roster (owner: "update it too as we agreed") - BEST1STEP-20261221-12EA
- `Best 1-Step - FTMO 1-Step guard.bat`, `Ready for FTMO.bat` and the setup now install the same 12 EAs as the no-guard BAT: XAU RSI VWAP out, USDJPY Range Breakout
  (NYC + Daily) in. Owner decision against the sim: guarded FTMO 1-Step $100k 0.5% (MRSI vs CUR, in-sample): pass <=60 / 180 d 38.0 / 83.4% vs 48.5 / 88.7%,
  lost 9.8% vs 7.8%, median 65 vs 54 d (`../../Best 1-Step USDJPY Merged 2026-12-20/`).
- Guarded merged chart: real buy / sell stop orders through EVERY guard check (FTMOAllowStopOrders=true, FTMOStopOrdersNoChecks=false), FTMOEntryRiskFactor 0.5
  (each slot at most half the per-trade cap; the installer sets it and shows it in the risk table). New guard input FTMOStopOrderMagicSpan (default 1 = old behaviour;
  2 on this chart) so the guard deletes BOTH slots' pending stops at a loss latch, the daily reserve or the best-day cap. Pending stops with an SL count as open risk
  (up to 4 orders x 0.25% while waiting).
- Checks: 24 wrappers compiled 0 errors; all Best 1-Step BATs (guard, no guard, Ready for FTMO, setup) -ValidateOnly PASS; no-guard sources / sets byte-identical to the
  parity-checked build. The guard refuses the tester: the guarded merged chart is NOT natively tested. Backups: before-guardedmerged/, merged_ng.before-guarded.py,
  build.before-guardedmerged-run.py.

## 2026-12-21 (latest) REVERTED: both builds back to the 12 EAs with XAU RSI VWAP (owner: "revert these profile changes just mark it as new light green for a profile idea")
- Guarded = the pushed clear-comments build (commit 0e4070b48, BEST1STEP-20261215-12EA); no guard = the parity-checked clear-comments build (`parity/PARITY_COMMENTS.json`);
  build.py = build.before-mergedng.py. Clear order comments are KEPT.
- The merged USDJPY EA stays ready for a future profile: `merged_ng.py` (no-guard + guarded wrappers, guard_patch FTMOStopOrderMagicSpan, installer_patch), native parity
  `parity/PARITY_MERGED_NG.json`. Not hooked into build.py. Reverted state kept in before-revert-merged/. -ValidateOnly PASS for all Best 1-Step BATs.

## 2026-12-21 Gold Donchian Scalper replaces 3 Way Gold (owner: "yes build the Donchian swap in both versions") - BEST1STEP-20261221-DONCHIAN-12EA
- Roster (guard + no guard, both phases): Nasdaq 5M (DI ON), USDJPY London, EMA3, US100 Selective ORB V3, XAU RSI VWAP, ORB VP Volume Confirmed, Overnight Bias ORB, Gold Breakout QL,
  Morning Momentum, USDJPY Gotobi, Nasdaq Efficiency Breakout, **Gold Donchian Scalper** (XAUUSD M1 chart, magic 26122001, comment "Gold Donchian Scalper"). 3 Way Gold is out.
- Why (`../../Best 1-Step Add Donchian 2026-12-21/README.md`, guarded FTMO 1-Step $100k 0.5%, 2020 -> 2026-12-15, in-sample): pass <=60 / 180 d 49.1 / 90.1% vs 47.1 / 89.0%, lost 7.1 vs 7.5%,
  median 57 d both, funded 3-year median $103.9k vs $94.0k. Removing 3 Way Gold alone: 90.2% but $91.6k.
- Live edits (`donchian.py`, asserted): slot by position side and signal close from the TP (the research EA kept both in its order comment); the trailing stop moves only in steps of
  >= 10% of the trail distance (InpTrailMinStepPct) = most stop changes on one day 96 instead of 1,374 (FTMO allows ~2,000 server requests a day, the guard stops entries at 1,400);
  restart-safe armed state; a refused entry is retried for 10 minutes only; minimum-lot handling (no guard always trades, guarded = the guard decides).
- Checks: native Model 4 2020-01-01 -> 2026-12-19 (`parity/PARITY_DONCHIAN.json`): step 0 = research EA 228 / 228 identical; installed build same 228 entries, +26.6% vs +26.5% at 0.5% risk;
  restart rule = running EA in 99.9% of ~21,600 checks (the journal lists each line twice) (`parity/DONCHIAN_RESTART.json`). Other 11 EAs: sources and sets byte-identical, recompiled. Four Best 1-Step BATs + two
  New Profiles BATs -ValidateOnly PASS. NOT natively tested: the guarded wrapper (the guard refuses the tester).
- Live charts keep 3 Way Gold until the BAT is re-run. An open 3 Way Gold trade then keeps its server-side SL / TP but loses its trailing / partial management. Backups: before-donchian/.
- Good Health was not rebuilt (parked); its build.py reads this builder.

## 2026-12-26: Nasdaq 5M skip while holding (InpCarryMode 0)
Owner: "apply skip everywhere". Nasdaq 5M now takes NO new trade while its previous trade is still open (was: close it and take the new signal = REPLACE, mode 2).
Input only (same EX5 source): guarded Best 1-Step, Firm Current 12, Firm Aggressive (rebuilt), no-guard Packages/Best1Step (SET + Package.json + Checksums.json in place),
Packages/Aggressive (rebuilt). Guard rules, weekend / holiday flat, news guard and all other EAs unchanged (sources byte-identical; EX5 bytes differ only because
MetaEditor output is not deterministic). Evidence: `Nasdaq 5M EMA120 1pct Since 2019 2026-12-26/SKIP.json` (EA alone DI ON PF 1.26 -> 1.30, +147 -> +163R) and
`Best 1-Step Nasdaq Skip 2026-12-26/` (guarded profile ~equal: pass <=180 d 87.3 -> 88.5%; 2026 path $100k +$785). In-sample. 50 BATs -ValidateOnly PASS.

## 2026-12-26 change (owner: "swap it with EMA3 and build the new profiles and make sure it respects the rules we have") - BEST1STEP-20261226-RANGEBREAK-12EA
- EMA3 REMOVED; **Gold Range Breakout** added (XAUUSD M5, magic 26122601, order comment "Gold Range Breakout"). Same change in Firm Current 12 and Steady 12 (13 charts).
- Rules (clean-room rebuild of the BM Trading Range Breakout, version CRB): range = high / low of 03:05-06:05 EET (EET = UTC+3 while US daylight saving, else UTC+2; on FTMO the server clock already
  is this clock), buy stop at the high + sell stop at the low, first breakout only, stop 1% of the range edge, no target, everything closed 18:55 EET.
- Source `../../Range Breakout Gold Since 2020 2026-12-26/EA/Range Breakout Gold Live.mq5`, edits in `rangebreak.py`: broker clock, restart-safe (today's entries from the deal history, a range
  broken while the EA was off is not traded late), guarded = market entry at the break through every guard check (InpVirtualStop), no guard = real stop orders, 0.5% of the current balance,
  minimum lot when the budget is below it (no guard always trades; guarded: the guard's minimum-lot rule).
- Native checks: live source = research ledger 1,764 / 1,764 identical trades (PARITY_LIVE.json); no-guard package EX5 1,764 / 1,764 identical paths (PARITY_PACKAGE.json); market entry at the
  break costs 0.003R / trade on Dukascopy real ticks (FILL_TICKS.json). Guarded wrapper not natively testable (the guard refuses the tester).
- Every other SET / source byte-identical to the previous build; 57 BATs -ValidateOnly PASS. Evidence and FTMO sims: `../../Best 1-Step Add Range Breakout 2026-12-26/`.
