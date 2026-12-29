# Research plan (owner's to-do list)

Created 2026-12-07. Owner: "update plan and be aware ... mark the plan when I ask about it".

**How to use this file:**
- Status marks: `[ ]` open, `[~]` in progress, `[x]` done, `[-]` dropped by the owner.
- Idea tags (owner 2026-12-20), set by the OWNER after each result:
  - GREEN = keep: later add it to the profile and simulate with it (list below).
  - LIGHT GREEN = good EA, but not for the current profile: candidate for a NEW profile built later (owner 2026-12-21).
  - YELLOW = not sure yet (kept, revisit).
  - RED = never (do not revisit or add).
  Tags are the owner's decision, not a statistical verdict; untagged results wait for the owner.

**Tag board** (update every time the owner tags an idea):
- GREEN: (none yet)
- LIGHT GREEN: G7 + G8 USDJPY range breakouts, merged EA as built (`USDJPY Range Breakouts Raw 2026-12-20/EA/USDJPY Range Merged.mq5`, slots "USDJPY Breakout NYC" / "USDJPY Breakout Daily"; raw pass, parity proven; worse inside the current Best 1-Step FTMO profile, sims in `Best 1-Step USDJPY Merged 2026-12-20/`); PROFILE IDEA for the future: Best 1-Step minus XAU RSI VWAP plus this merged EA (no guard +1,179R vs +984R, DD 37.5 vs 41.9R; guarded FTMO sims worse). Wrappers ready in `_00 Live profiles/Best 1-Step/merged_ng.py`; added to both BATs 2026-12-21 and reverted the same day (owner)
- LIGHT GREEN (owner 2026-12-23): NQ pre-market box, all 4 versions - raw plain box, raw trend version (15m SMA50/200), A1 (09:15 box, 6R, breakeven +1R, daily trend), B2 (08:30 box, stop at box middle, 6R, long only, 15m trend). EA `NQ Box Optimization 2026-12-23/EA/NQ Box Research EA.mq5` (inputs per version in study_native.py). MT5 (24 h USTEC copy, Model 1) 2020 -> 2026-12-19: +203.9 / +136.0 / +222.4 / +179.0R; same trades as Python. A1 / B2 failed the 2024 validation year (fitted on 2020-23). Not in any profile.
- SAVED PROFILE IDEA (owner 2026-12-21, "we come back for it next"): Core 7 + G7 + TT (`Best 1-Step Core 7 Plus 2026-12-21/README.md`): +1,178.5R PF 1.36 DD 31.4R vs current +983.5R DD 41.9R; guarded FTMO 1-Step 84.6% pass / 14.1% lost / 50 d vs 88.7% / 7.9% / 54 d (last 2 years 86.6% vs 100%). Not built (TT needs a stop for the guard). 2026-12-22 re-run with a TT stop (2 x ATR, `Best 1-Step Core 7 Plus Stop 2026-12-22/README.md`): pass <=180 d 88.8-88.9% / lost 8.8% vs current 90.1% / 7.1%; funded 3 y $84k vs $105k -> still worse, current profile kept.
- LIGHT GREEN (owner 2026-12-23): DAX 5 a.m. box breakout raw (`DAX 5am Box Raw 2026-12-23/`): 262 trades +23.7R PF 1.64 DD 2.6R; FTMO profile sim (`Best 1-Step Add DAX Box 2026-12-23/README.md`): pass 89.6 vs 90.1%, lost 8.2 vs 7.1%, funded 3 y $98.6k vs $103.9k -> NOT added.
- LIGHT GREEN (owner 2026-12-24): tradebydata_en reel survivors, all passed the full raw gates + MC / 2x spread / random entry / best-day (`Reels Robustness 2026-12-24/RESULTS.json`): GBPJPY Monday buy 08-20 UTC +26.8R PF 1.65 (clumped DD flag), EURJPY Monday buy +21.0R PF 1.56, gold first M5 candle buy (green, above prior 16:00 NY) +36.2R PF 1.39, gold London first-hour box (+13:30 retry) +137.8R PF 1.10 (break-even 3.4x spread). No-stop rules need a protective stop for the guard; FTMO profile fit study 2026-12-24.
- LIGHT GREEN (owner 2026-12-24): Nasdaq Noise Band QL2 (QuantLab video FAhbMNE5-TQ, `Noise Band QL2 Raw 2026-12-24/REPORT.md`): USTEC H1, ref 09:00 NY, band 1.4 x sqrt(K) x 28-candle average, checks 10:00-13:00 NY, stop = band, 2R, flat 15:55. MT5 Model 1 2020 -> 2026-12-19: 807 trades (9.7/month) +118.4R PF 1.33 DD 11.9R, every year positive, random direction +0.2 / +15.6R, MC 0%, 2x cost +86.5R, random entry p 0.005. S&P (PF 1.14) and DAX (video settings deduced: 1,317 trades, PF 1.03, 2023 -30.6R) rejected. Profile fit study `Best 1-Step Add Noise Band QL 2026-12-24/`.
- YELLOW (owner 2026-12-23): Larry Williams Nasdaq volatility breakout (`YouTube Pair 2026-12-23/`, EA mode 1): +95.8R PF 1.25, 2024 check year -3.2R. Optimised pick ALSO YELLOW (owner 2026-12-23; `LW Breakout Optimization 2026-12-23/`, MT5 +62.4R PF 1.42, walk-forward fail). FTMO profile sim (`Best 1-Step Add Larry Williams 2026-12-23/README.md`, raw + protective stop): + LW / instead of Selective both lower the funded 3 y median ($97.1k / $96.2k vs $103.9k) -> profile unchanged.
- YELLOW (owner 2026-12-24): EURUSD Frankfurt fix (tradebydata_en reel DhV68h3heVw; `EURUSD Frankfurt Fix Raw 2026-12-24/`): Tue-Fri sell 09:00 London, 40-pip stop, out 13:00 London. MT5 Model 1 2020-26, 1 lot: +69.6R +$27.8k PF 1.28 1,447 trades (17.3/month), dev/val/OOS +56.9/-1.6/+14.3R (fails the raw gate on validation), random side -26.4 / -15.1R, Monday -13.1R; ~+0.05R (2 pips) a trade, thin vs costs. Random entry / MC / 2x spread not run.
- YELLOW: G1 Donchian Channel Scalper XAUUSD (`Donchian Scalper Raw 2026-12-20/`); G10 Turnaround Tuesday DE40 (`DE40 Turnaround Tuesday Raw 2026-12-21/`); E13 Nasdaq wide-yesterday morning long (`Nasdaq Wide Yesterday Morning Raw 2026-12-21/`, owner 2026-12-23)
- YELLOW (owner 2026-12-28): GBPJPY Monday (tradebydata_en reel Dhf5o9pBJIH; `GBPJPY Monday Raw 2026-12-28/`): buy Monday 04:00 New York, close 16:00 New York, no stop, 1 lot. FTMO prices MT5 Model 1 2020 -> 2026-12-28: 361 trades (4.3/month) +23.9R PF 1.58 win 56.5% DD 4.6R, every year but 2021 (-0.0R) positive, 1 lot +$29.7k. Optimisation (`GBPJPY Monday Optimization 2026-12-28/`, 8,610 settings): NO_IMPROVEMENT_AT_VALIDATION, walk-forward FAIL p 0.20 -> keep raw; a 1% price stop costs ~2.6R over 7 y (STOP_DIAG.json).
- YELLOW (owner 2026-12-28): Nasdaq two down days (reel scuta_net; `Nasdaq Two Down Days Raw 2026-12-28/`): buy US100 15:55 NY after 2 lower closes, sell 3 trading days later, no stop, $100k notional. US100.h20 MT5 Model 1 2020 -> 2026-12-24: 203 trades (2.4/month) +66.8R PF 1.38 closed DD 30.4R, 2021 / 2022 negative. Optimisation: `Nasdaq Two Down Days Optimization 2026-12-28/`.
- LIGHT GREEN (owner 2026-12-28): Gold NightFollow (tradebydata_en reel DhgOKBQBbFh; `Gold NightFollow Raw 2026-12-28/`): 08:00 NY vs prior 16:00 NY price -> follow (buy higher / sell lower), 1% stop, out 16:00 NY, every weekday. FTMO gold (2021 Dukascopy) MT5 Model 1 2020 -> 2026-12-24, 0.1 lot: 1,745 trades (20.8/month) +80.8R PF 1.17 win 51.5% DD 12.8R, every year positive (2021 +0.9, 2022 +1.6, 2026 +32.0R); dev/val/OOS +28.6/+9.3/+42.9R; longs +30.6R, shorts +50.3R; 0.1 lot +$26.6k (claim ~$22k since 2025: ours ~$18.8k). 2026-12-29: stage B version ADDED to Current 12 (Best 1-Step), Steady 12 and Best Plus 16, replacing XAU RSI VWAP + US100 Selective ORB V3 (owner; `Profiles Swap NightFollow 2026-12-29/`).
- RED (owner 2026-12-28): EMA 12 / 100 cross, always in the market (owner TradingView idea; `EMA 12 100 Cross Raw 2026-12-28/`): H1, FTMO prices 2020 -> latest, $100k notional, no stop: BTCUSD 901 trades -14.9R PF 0.99 DD 195R (swap -$216k), XAUUSD 682 trades +3.8R PF 1.01, US100 633 trades -51.4R PF 0.89; longs positive, shorts lose. M5 run stopped unfinished by the owner.
- YELLOW (owner 2026-12-30): Event Stack (Matteo Conti reel Dhikxh8gs9Y; `Event Stack Raw 2026-12-30/`, `Event Stack Optimization 2026-12-30/REPORT.md`): 5 Nasdaq event legs from the papers (pre-FOMC night, expiry Friday, day after expiry, Monday, weak-close rebound). Raw stack all long 748 trades (9/month) +72.0R PF 1.22 win 55.7% DD 34.4R, 4/7 years. Optimisation (16,806 combinations + 336 exits): pick = pre-FOMC long + expiry-day SHORT 09:30-15:55 + day-after-expiry long, 222 trades (2.7/month) +52.8R PF 1.78 DD 7.6R, val +7.5R, 2025-26 +4.1R, walk-forward FAIL p 0.55 -> not qualified, no EA built. Claim (PF 1.7, 68% win, 7/7 years) not reproduced.
- YELLOW (owner 2026-12-25): USDJPY London lunch box (Alpha Unpacked short AjC2XuN2Tw0; `USDJPY London Lunch Box Raw 2026-12-25/REPORT.md`): 11:00-13:00 London M1 box, stops both sides OCO, SL other side, out 17:00 London. MT5 Model 1 2020 -> 2026-12-19, 1%: 1,733 trades (20.7/month) +205.2R PF 1.24 DD 39.6R, dev/val/OOS +184.8/+37.6/-17.2R (2025 -3.7R, 2026 -16.8R) -> fails the raw gate (edge gone since 2025); random hours +17.5 / -71.6R. Revisit if it recovers.
- RED: G2 Go Long US100 (`Go Long US100 Raw 2026-12-20/`); G9 Range Breakout DE40 (`DE40 Range Breakout Raw 2026-12-21/`); G3 ATR Expansion XAUUSD (`XAU ATR Expansion Raw 2026-12-21/`); One Simple Rule monthly SMA12 (`One Simple Rule Raw 2026-12-23/`, owner 2026-12-23); ORB + yesterday sweep reel Dha86q0OFJG (`ORB Sweep Reel Raw 2026-12-26/`, owner 2026-12-26)
- When the owner asks about "the plan", read this file and report it item by item.
- Mark items done with the date and a link to the study folder.
- Add new ideas the owner sends here (pasted clips, videos, channels) before testing them.
- All tests follow PIPELINE.md:
  - raw rules frozen first;
  - buy & hold comparison;
  - controls, Monte Carlo and cost stress;
  - optimisation only with approval.

## G. AlgoTradingHub templates (owner 2026-12-20) - NEXT UP
Source: app.algotradinghub.io/strategies (owner's login, 19 templates, rules read from each template's Source view 2026-12-20, read only; the site shows no backtests).
Times: the templates' "server" clock = New York + 7 h. Owner order: the scalper FIRST, then the rest only when the owner says "process the rest".
Order update (owner 2026-12-20): G1 scalper -> G2 Go Long US100 -> then ALL USDJPY ideas first (G7, G8) -> the rest.
Full raw pipeline each (frozen RULES.md, native MT5, buy & hold, controls, Monte Carlo, cost stress); no optimisation without approval.
- [x] G1. YELLOW (owner 2026-12-20). (DONE 2026-12-20 RAW PASS: MAIN +63.2% PF 1.51, 260 trades 2.7/month, eq DD 6.7%, dev/val/OOS +30.8/+8.0/+11.5R, random-entry p 0.005, MC 0/0%, corr 0.27 with GBQL; `Donchian Scalper Raw 2026-12-20/REPORT.md`; stage 5 awaits owner) Donchian Channel Scalper, XAUUSD (template 33020): M1 close > highest high of the last 175 H1 bars (two closed H1 bars back) -> buy at market; close < lowest low -> sell.
  Re-arm a side only after an M1 close beyond the channel middle. SL 0.5% / TP 1.0% of price, trailing 0.1% of price after +0.5%. Risk 1% of balance; long + short can coexist.
  Close to Gold Breakout QL (150 h channel): measure correlation with the profile.
- [x] G2. RED (owner 2026-12-20). Go Long US100 (33028): 11:05-15:30 NY, buy at market when the last M1 bar makes a new server-day high (day starts 17:00 NY); $10k notional, no SL / TP; close 15:30 NY. (DONE 2026-12-20: native Model 4 USTEC 2019-07-16 -> 2026-12-19, $10k notional: 802 trades (9/month) +23.6% PF 1.15 eqDD 7.5%; random time -38.4% / -5.9%, every day 11:05 +7.1%, 09:30-day high +24.6% PF 1.11; buy & hold +45.5% DD 73.7%. Owner tagged RED before the full report.)
- [x] G3. RED (owner 2026-12-21, before results: "looks bad"; `XAU ATR Expansion Raw 2026-12-21/`; results confirm: -11.3R PF 0.96, 445 trades, OOS -25.4R, random direction better). ATR Expansion XAUUSD (33018): H1 bar range > 2.5 x SMA ATR(120) of the prior bar; bullish with upper wick <= 20% of range -> buy at close (bearish mirror); SL 1% / TP 2% of price; $100 risk.
- [x] G4. STOPPED by the owner 2026-12-21 ("looks bad"; `US100 Friday Range Monday Short Raw 2026-12-21/`: only MAIN finished, 88 trades ~1/month -1.8% PF 0.97, eqDD 29.7%; controls not run). Friday Range Monday Short US100 (33022): Monday 09:30 NY open, after a normal Thu + Fri; Friday RTH high <= Thursday RTH high and Monday open inside Friday's RTH range -> sell;
  SL open + 0.1 x D1 ATR(14), TP open - 1.0 x ATR; skip if stop > 50 pts; flat 16:00 NY.
- [x] G5. SKIPPED by the owner 2026-12-21 ("looks bad"; `US500 FU Retest Raw 2026-12-21/`: MAIN 176 trades -4.6% PF 0.93 eqDD 14.69%; controls not run). 4H FU Retest US500 (33031): Asia 02:00-05:59 NY; 06:00-09:59 swept the Asia low but last close > Asia high (long; short mirror); 10:00-14:00 enter on the first bar touching the
  06-10 range midpoint; SL 4 x ATR(14 M15), TP 0.5 x SL; 1 trade/day; no time exit.
- [x] G6. STOPPED by the owner 2026-12-21 ("super bad"; `US100 TJR Asia Sweep Raw 2026-12-21/`: MAIN 1,695 trades -85.5% PF 0.68 eqDD 87.6%; reversed versions (Addendum 1) stopped before finishing). TJR Asian Session Sweep US100 (33021): Asia = 60 M5 bars before 03:00 NY; London 03:00-07:00 entries after a sweep of one side + structure break (two-candle swings, >= 4 bars);
  SL London high / low so far, TP the opposite Asia extreme; 1/day; close 08:00 NY. (Similar CRT sweep ideas failed before.)
- [x] G7. LIGHT GREEN (owner 2026-12-21; was YELLOW 2026-12-20). Range Breakout USDJPY (33029): range 20:00-23:00 NY (180 M1 bars); 23:00 stops both sides, SL opposite side, no TP, OCO; cancel / close 11:00 NY; $100 risk. (DONE 2026-12-20 RAW PASS, `USDJPY Range Breakouts Raw 2026-12-20/`: native Model 4 2019-01 -> 2026-12-19, 1%: +221.9R PF 1.23 2,001 trades (20.9/month), dev/val/OOS +121.6/+23.9/+76.4R; random-entry p<=0.01, MC 0%; G7/G8 corr 0.72 = same trade, pick one; corr with USDJPY London 0.23-0.28.)
  (BM's Range Breakout on USDJPY FTMO: +32.7R PF 1.16, MC fail - weak.)
- [x] G8. LIGHT GREEN (owner 2026-12-21; was YELLOW 2026-12-20). Daily Range Breakout USDJPY (33019): Bucharest H1 range 00:00-06:00; 06:00 stops both sides, SL opposite, no TP, OCO, 1 trade/day; cancel / close 21:00 Bucharest; 0.1 lot. (DONE 2026-12-20 RAW PASS, `USDJPY Range Breakouts Raw 2026-12-20/`: native Model 4 2019-01 -> 2026-12-19, 1%: +180.6R PF 1.24 1,779 trades (18.6/month), dev/val/OOS +108.5/+24.5/+47.6R; random-entry p<=0.01, MC 0%; G7/G8 corr 0.72 = same trade, pick one; corr with USDJPY London 0.23-0.28.)
- [x] G9. RED (owner 2026-12-21). Range Breakout DE40 (33030): range 01:00-04:00 NY (~07:00-10:00 CET); 04:00 stops both sides, SL opposite, no TP, OCO; cancel / close 11:00 NY; $100 risk. Never tested on DE40. (DONE 2026-12-21 RAW FAIL, `DE40 Range Breakout Raw 2026-12-21/`: Exness DE30 native Model 4 2019-07-16 -> 2026-12-19, 1%: +54.7R PF 1.09 1,737 trades (19.5/month), dev/val/OOS -8.7/+29.7/+33.8R; random-entry p 0.12, MC resample 7.7%; beats random-hour controls; profit only since 2024.)
- [x] G10. YELLOW (owner 2026-12-21). Turnaround Tuesday DE40 (33023): Monday 02:05-15:55 NY buy at market the first time bid < D1 SMA40; $10k notional, no SL / TP; close Tuesday 15:55 NY. (DONE 2026-12-21 RAW PASS, `DE40 Turnaround Tuesday Raw 2026-12-21/`: new clean-room EA, Exness DE30 native Model 4 2019-07-16 -> 2026-12-19, $10k notional, 1R = $100: 161 trades (1.8/month) +64.4R PF 1.86 win 61% closed DD 7.5R eqDD 13.9%, dev/val/OOS +36.4/+2.3/+25.8R (val only 15 trades), every full year positive; random-entry p 0.005, MC 0.3/0%, 2x cost +59R; controls Tue +49.6R, Wed +6.8R, Thu -34.5R, no-SMA +61.2R PF 1.35.)
  (BM's version passed our raw screen on DE30 PF 2.38; needs our own clean EA.) US30 (33025) / US100 (33024) templates assumed the same rules (code not read).
  DONE 2026-12-24 on US30 / US100 (`Index Turnaround Tuesday Raw 2026-12-24/REPORT.md`, same EX5, MT5 Model 1 on 24 h broker bars from 2020): US30 +43.7R PF 1.64, US100 +68.4R PF 1.77 (1.7/month); all gates pass except every-Monday-no-SMA earns more in total (per trade less); 2020 = 43-57% of R; corr 0.55-0.72 with the DAX version. Owner to tag.
- [x] G11. ATR Candle Breakout Gold (33026), tag pending (YELLOW suggested). DONE 2026-12-21 RAW PASS without weekend closes (+296.0R PF 1.34, 983 trades 11.8/month), FAIL with them (+96.3R PF 1.14): `XAU ATR Candle Breakout Raw 2026-12-21/`; FTMO profile sims REJECTED (lost 10.5-17% of challenges vs 7.5%): `Best 1-Step Add ATR Candle 2026-12-21/README.md`.
- Not queued (already tested or duplicates): Range Breakout gold, IBS US100 / US30 / US500 / JP225 / Index Basket (our IBS studies), RSI + EMA Confluence H4 (rare).

## H. Instagram reels batch (owner 2026-12-23) - `Reels Batch 2026-12-23/REPORT.md`
- [x] Reel 1 NQ pre-market box 09:00-09:30 NY breakout, 3R, out 16:00 (+ 15m SMA50/200 trend): RAW PASS both (box +176.4R PF 1.16 20.8/month; trend +119.9R PF 1.21
  10.7/month; dev/val/oos positive, random-entry p 0.01 / 0.005, MC ok, 2x cost ok; random-sides warning for the plain box; corr 0.42 / 0.32 with the profile). Python tick
  replay only (tester Friday problem); native confirmation pending. Owner to tag.
- [x] YouTube pair (2026-12-23, `YouTube Pair 2026-12-23/REPORT.md`): gold 15-min ORB (Alpha Unpacked) REJECTED -13.2R PF 0.99; Larry Williams Nasdaq breakout (Algovibes)
  +95.8R PF 1.25 1,320 trades, coin flip p 0.001, random entry p 0.005, but 2024 check year -3.2R -> fails the raw gate there; reversal sensitivity +91.9R positive every window. YELLOW (owner 2026-12-23). Stage 5 (`LW Breakout Optimization 2026-12-23/REPORT.md`): pick passes validation but walk-forward FAILS (p 0.51) and last 2 years -0.4R -> keep raw.
- [x] 2026-12-23 profile Nasdaq EAs on US30 / US500 / DAX (`Nasdaq EAs On Other Indices 2026-12-23/REPORT.md`): only US500 ONB (+62.0R PF 1.17) and US500 NEB (+119.7R PF 1.17) pass the raw screen; corr 0.60 with their USTEC versions, ~70% same trade days. US30 / DAX nothing. FTMO sim (`Best 1-Step Add US500 2026-12-23/README.md`): + ONB / + NEB / + both fail 10.6 / 15.0 / 18.4% (current 7.1%), funded 3 y $76.5k / $52.1k / $40.9k vs $103.9k -> NOT added.
- [x] 2026-12-23 DAX 5 a.m. box breakout (Strange Labs 3eIAedfvGfI; `DAX 5am Box Raw 2026-12-23/REPORT.md`): RAW PASS, 262 trades (3.1/month) +23.7R PF 1.64 DD 2.6R, dev / val / OOS +8.1 / +4.8 / +10.8R, random-entry p 0.015. Awaiting owner tag. Stage 5 (`DAX Box Optimization 2026-12-23/REPORT.md`): NO_IMPROVEMENT_AT_VALIDATION; best trail version (5 ATR stop, 2 ATR trail after +1R, 17:30) MT5 +38.0R but DD 4.4R, unseen +4R only -> keep raw.
- [x] NQ box in Best 1-Step FTMO sims (`Best 1-Step Add NQ Box 2026-12-23/README.md`): no variant beats the current profile by the frozen rule (best + B2 $105.8k vs $103.9k funded 3 y median; A1+B2 $98.8k, more funded losses). Profile unchanged.
- [x] LIGHT GREEN all 4 versions (owner 2026-12-23). Stage 5 optimisation of both box versions (`NQ Box Optimization 2026-12-23/REPORT.md`): NO_IMPROVEMENT_AT_VALIDATION in both tracks (4,219 configs; dev
  finalists PF 1.6-1.9 fell to 1.03-1.31 in validation); raw versions stay. Walk-forward A FAIL, B PASS (p 0.088).
- [x] Reel 2 gold buy 13:30 NY / sell 08:20 NY: FAIL (+33.5R PF 1.07, dev -26.5R, swap + costs -57R). Owner to tag.
- [x] Reel 3 BTC buy 21:00 / sell 23:00 UTC (native): FAIL (+32.1R PF 1.05, 2022 -35R, last 12 m -15R). Owner to tag.
- [x] Reel 4 gold H4 close above prior high, stop candle low, 4R: FAIL (+40.3R PF 1.10, dev -42R, DD 66R). Owner to tag.
- [-] Reel 5 (DhRLMGrhoRz): no rules.
- [x] 2026-12-24 Turnaround Tuesday US100 into Best 1-Step (`Best 1-Step Add US100 TT 2026-12-24/README.md`): with a 2-ATR stop the lane is only +8.4R; FTMO 1-Step 0.5% pass <=180 d 90.1 vs 90.1%, lost 7.5 vs 7.1%, funded 3 y $101.1k vs $103.9k (every Monday $97.5k) -> NOT added.
- [x] 2026-12-24 YouTube short Vw04ZoQPjrI (Dumb Money Hunter level ranking, no entry rules; owner: build our version + DMC filter) (`DMC Level Destination Raw 2026-12-24/REPORT.md`): our version FAILS (US100 -7.3R PF 0.92, gold +4.1R PF 1.09); as a filter on our DMC EAs the D1 EMA50 trend part halves DD (DMC Current XAU +18.1R vs +12.9R, DD 24.7 vs 50.5R; DMC Fresh XAU PF 1.57 vs 1.31), the untested-level part adds nothing. Owner to tag.
- [x] RED (owner 2026-12-26). 2026-12-26 reel proplensapp Dha86q0OFJG ORB + yesterday high / low sweeps: REJECTED (`ORB Sweep Reel Raw 2026-12-26/REPORT.md`): USTEC native 2020-26 MAIN -136.1R PF 0.85 win 47.9% (claim 74%); ORB only +15.8R PF 1.06; sweeps -153.2R.
- [x] RED (owner 2026-12-24). 2026-12-24 reel patternexit DhTR-aCRvpr "S&P 500 only at night" (buy 4 PM close, sell 9:30 open): REJECTED (`SP500 Night Session Raw 2026-12-24/REPORT.md`): US500 CFD MT5 2020-26 -61.2R PF 0.87, 1,735 trades; +33.5R before costs but swap -85.4R; reel's 3 years +5.3R.

## A. Open decisions / unfinished work (carried over)
- [x] A1. (done 2026-12-08, owner: "no guard should run the trade no matter what": Best 1-Step no guard GBQL + Gotobi now trade the broker minimum lot instead of skipping; the other 11 already rounded up; margin / broker rejects still stop a trade; native test `_00 Live profiles/Best 1-Step/parity/MINLOT.json`) No-guard package: also trade the broker minimum lot when it risks <= 1.5x the budget? (owner question, unanswered)
- [ ] A2. Second account: Range Breakout gold at 2% is the pick (`Second Account 2026-12-06/`). Not built. Blockers:
  - FTMO's no-opposite-positions rule across accounts (gold);
  - Range Breakout DST hours;
  - guarded wrapper with 1 trade/day.
- [ ] A3. Edge 10 package installs the OLD Nasdaq 5M (skip-the-day, no InpCarryMode). Fix it to REPLACE.
- [-] A4. (owner 2026-12-08: forget the other profiles) Other profiles still default the Nasdaq 5M risk factor to 0.75 (Best 1-Step uses 1.0). Align or leave as is?
- [x] A5. (done 2026-12-08 for Best 1-Step + Ready for FTMO: NEW / CONTINUE question, guard inputs FTMOInitialBalance / FTMO1HighWaterSeed / FTMO1BestDaySeed; ftmo 1_step / Core 9 / P4 not changed) ftmo 1_step: a mid-challenge rerun re-bases the guard below FTMO's trailing floor; the installer should ask for the FTMO high-water mark.
- [x] A6. (done 2026-12-08: base $3,597 / month, 3 y $119.6k; + Gotobi $4,047, $133.4k, `Best 1-Step Add Gotobi 2026-12-08/`) Best 1-Step funded sim (`guard2.py`, floor OFF, withdrawals accepted): the challenge part is done, but the funded jobs never finished.
- [-] A7. Portfolio P7 (partly run): superseded by Best 1-Step; drop unless the owner wants it.
- [ ] A8. Website:
  - research-only changes and research listings are local only (VPS not updated);
  - portfolio histories have not been re-simulated since Nasdaq ATR6 / REPLACE.
- [ ] A9. Buy & hold comparison for the OLDER EAs (the owner said they would revisit).

## B. Futures / prop
- [x] B1. Topstep simulation of Best 1-Step (2026-12-07, `Topstep Futures Best 1-Step 2026-12-07/`).
- [ ] B2. Real futures data:
  - Databento (CME 1-minute MNQ / MGC / 6J / ES) -> MT5 custom symbols -> native rerun of the bots with flat 15:10 CT -> redo B1.
  - Needs: owner sign-up + approval to download.
- [x] B2a. DONE 2026-12-07 (`Ava Nasdaq Topstep 2026-12-07/README.md`): Nasdaq bots natively on Ava ENQc1, 1 contract, $50k, Model 1, results per MNQ + Topstep 50K per bot. Best: ONB + MOM $300 risk 72% pass <=120 d, fail 20%; safest ONB 1 MNQ / MOM 2 MNQ 0% fail.
- [x] B2c. DONE 2026-12-07 (`Ava Gold Topstep 2026-12-07/README.md`): gold bots on Ava GCEc1 (2024-03 ->, 1 contract, Model 1) + Topstep vs IQ Capital (Core / Core-DLL / Rapid / Flex, official rules) for gold and Nasdaq. Best: ONB + MOM + Gold Breakout QL A 1 micro each ~91% pass <=120 d, 0% fail, both firms; IQ Core unusable funded ($250 position-loss cap). ORB VP VC not testable (needs real ticks).
  Original note - FREE first step: Ava demo has real CME continuous futures in the isolated copy `_Backtests/MT5-Ava-Futures-20260909`:
  - ENQc1 from 2021 (98% quality); GCEc1 / SIEc1 only from 2024-02-28 (65-68%); no 6J.
  - Run the Nasdaq bots there natively with flat 15:10 CT, then redo the Topstep sim on those trades.
  - Never touch the running Ava terminal or its live "Calyx-Ava-Futures-Top10" profile.
- [-] B2b. (owner 2026-12-08: forget Ava) Ava live demo profile uses the December 2026 contracts (MNQZ26 / MGCZ26 / SILZ26). Roll and reinstall before expiry (needs the owner's go).
- [ ] B3. Apex / other futures firms. Rules first from the firms' own pages (third-party pages conflict).
- [ ] B4. Futures ports of the bots (only Nasdaq 5M has a Quantower port; order handling untested).

## C. Matteo Conti video "How to scale a $500k Funded with a bulletproof process" (youtube _p0sQu9wsnk)
- [x] C1. Twin Continuation (sheet page 4/7): Morning Momentum is in Best 1-Step; Swing Breakout rejected.
- [x] C2. Relative Strength (page 6/7): raw PASS, optimisation no improvement, not added (library).
- [x] C3. Noise Band 15M (page 7/7): rejected. Noise Area paper version passed (library).
- [x] C4. **Strategy health-tracking process** from that video (owner 2026-12-07: "there was a health track process, add it to plan").
  DONE 2026-12-09/10 (local website only): `/strategy-health` page + API, synced ledgers, 8 research listings, FTMO Good Health sim, Good Health profile built (`_00 Live profiles/Good Health/`).
  - Steps: extract his process from the video (transcript / frames), then compare with our `_Ops Monitor` (`kill_switch.py`, `go_live.py`, weekly debrief).
  - Proposal: a live-vs-backtest health monitor per EA (rolling R, drawdown vs historical, trade-frequency drift, kill / pause rules).
- [ ] C5. Sheet pages 1, 2, 3 and 5 have not been read. Needs the PDF or clearer frames.

## D. PLB v4: USDJPY overnight range breakout (owner paste 2026-12-07)
- [x] D1. Raw test. DONE 2026-12-08 (`USDJPY Gotobi PLB Raw 2026-12-08/REPORT.md`): assumed rules FAIL (PF 1.10, MC randomize 98% red, 245 trades/yr vs claimed 78); NY22 sensitivity = lead only. Claim:
  - Rules: USDJPY; mark the overnight range; buy stop above and sell stop below; everything closed by 22:00.
  - Results: since 2018, $100k -> $338k, 703 trades (~78 / year), worst equity DD ~7%.
  - Per crisis window: Feb 2018 -0.7%; late 2018 +7%; 2019 +2% (weakest year, deepest DD); Mar 2020 +2.5%; 2022 +11.5%; Aug 2024 +3%; Apr 2025 flat; autumn 2026 +1.6%.
- [x] D2. (frozen as ASSUMPTIONS in RULES.md 2026-12-08; real PLB v4 rules still unknown) Rules to pin down before freezing RULES.md: range hours / time zone, the 22:00 time zone, stop / target, both sides or OCO, risk per trade, version-4 details.
- [x] D3. DONE 2026-12-08: PLB MAIN daily corr 0.34 with London Open Momentum (75% same direction); Gotobi corr 0.005. Compare with our USDJPY London Open Momentum (same pair, similar idea): overlap, daily correlation, added value to Best 1-Step.

## F. XAUUSD news bots rebuild (owner 2026-12-09: NFP / CPI / FOMC only, less over-fitted, more realistic)
- [x] F1. DONE 2026-12-09 raw (`XAU News Rebuild Raw 2026-12-09/REPORT.md`): Dukascopy real ticks, 347 releases 2016-26. Straddle / first-candle breakout / 5-min pullback all FAIL
  (straddle -541R; +344R only if filled at the order price = the tester illusion). S4 FOMC press conference PASSES (68 trades, +16.4R, PF 1.94; ~6 trades a year).
- [x] F2. DONE 2026-12-09 (Addendum 1): straddle 10 s before + aggressive ATR trail -373R; best-case fills -166R. REJECTED.
- [x] F3. DONE 2026-12-09 (Addendum 2): same on Ava CME gold futures (56 releases 2024-26): -67R (CFD -99R); positive only with 0 ms fills (+44R, +1.1R without the 5 best). REJECTED.
- [x] F4. DONE 2026-12-22 (`FOMC Gold Presser Optimization 2026-12-22/REPORT.md`): 5,400 configs from 2020; pick (14:40, 4A, no target, BE 1R) dev / val +10.0 / +8.8R but OOS +4.4R vs raw +7.7R, walk-forward p 0.15 FAIL -> NOT QUALIFIED, keep raw.
- [ ] F5. Optional (needs owner OK to place DEMO orders): measure real Ava stop-order fills at an NFP release (next listed 2027-01-09).

## E. Algovibes channel (youtube.com/@Algovibes, 382 videos; list read 2026-12-07)
He rebuilds other people's strategies on futures 1-minute data with random "twin" controls, costs and multiple-testing corrections.
Rules are in the video / his paid lab, so step 1 for each item is extracting the rules from the video.

**E-1. High priority (testable on our CFDs, intraday index / FX / gold, strategy he could not break)**
- [x] E1. DONE 2026-12-08 (`Viewer Nasdaq Day Trade Raw 2026-12-08/REPORT.md`): USTEC PASSES the raw gate - MAIN 1,125 trades +163.6R PF 1.28, EXIT (no trail) +234.3R PF 1.36, random-entry p 0.005, MC 0/0%; US500 / US30 fail. Next = Best 1-Step add-on sim (owner). vP9YNnrftiA (2026-12-06) "A Viewer Built a Day Trading Strategy I Couldn't Break": a member's Nasdaq day-trading strategy (32 pages, 3,750 combos); survived luck tests, 80 settings, 4x costs, every big US index.
- [x] E2. (DONE 2026-12-09 REJECTED: -94.7%, loses before commission on the CFD spread; `Paper VWAP ORB Raw 2026-12-08/`) hA07k__fdfU (2026-12-02) VWAP "Holy Grail" paper (Zarattini & Aziz): QQQ / TQQQ 1-minute, side vs VWAP. He matched the paper; the bid/ask spread hurts. Test on USTEC.
- [x] E3. (DONE 2026-12-09 FAILS raw gate: +56% PF 1.06, MC fail, last 12 m -6.9R; `Paper VWAP ORB Raw 2026-12-08/`) hrsyFccgOOE (2026-11-25) 2023 paper "one trade a day on QQQ decided by the first 5-minute candle" (5-min ORB, $25k -> $192k). One version "I couldn't kill"; another dies at 2 cents slippage. Test on USTEC.
- [x] E4. DONE 2026-12-08: Gotobi PASSES the raw gate on Dukascopy real ticks (782 trades, +2.6 pips, PF 1.83, every year positive, random calendars p<0.0001). 5JrP-Abm0bg (2026-11-07) **Gotobi USDJPY**: sell right after the Tokyo fix on gotobi days (5th / 10th / 15th / 20th / 25th / 30th). Survived 10,000 random calendars and an independent rebuild. Pair with D (USDJPY).
- [x] E5. (done 2026-12-09: description + transcript read; the full list of 21 is only in his paid lab (lab.wisequant.app), the video names 6:
  overnight bias ORB = our ONB (in Best 1-Step; his PF 1.5 vs ours 1.35); overnight range breakout = TESTED 2026-12-09 REJECTED (`Overnight Range Breakout Raw 2026-12-09/`: FTMO US100 -41.8% PF 0.84, 691 trades, worse than random entries p 0.83; swap eats it, PF ~0.98 before swap);
  drift VWAP = our DRIFT (dropped, PF 0.99); Fabio ORB (rejected 2026-12-02); Vault Break (tested, fails gate); CPI continuation (his check 47% = coin flip, skip).
  Also already done from Conti: Twin Continuation, Relative Strength, Noise Band, Protocol ORB.) YefV4cNKrrw (2026-11-22) "Matteo Conti Didn't Like My Video. So I Tested Everything": 21 Conti strategies with clear rules. Get the list, mark the ones we already tested, test the rest.
- [x] E6. STOPPED by the owner 2026-12-21 ("looks bad"; `Nasdaq 30m ORB Survivor Raw 2026-12-21/`: = 30-min Nasdaq ORB, close beyond the 09:30-10:00 box, stop other side, hold to the close; USTEC 2019-07 -> 2026-12 MAIN 1,893 trades +1.2% PF 1.00, V2 (longs, no Mondays) 793 trades +6.4% PF 1.02, random direction -19.3%). 8wJQrfn_otM (2026-10-03) 1,000 day-trading strategies on 10 futures markets: "one strategy, on one market, survived; not AI, not an indicator". Find which one.
- [ ] E7. lJXSgvtUa8I (2026-09-20) 10 viral strategies: one survived barely. EruGJ-YIBWA (2026-09-25) "$267,715 strategy" frozen and retested. Find the rules.
- [x] E8. STOPPED by the owner 2026-12-21 before any result ("looks bad from the start"; `Nasdaq Red Day Overnight Raw 2026-12-21/`: Conti rule = buy USTEC 18:00 NY after a red close-to-close day, sell 04:00 NY; near-identical X04 variant in `Nasdaq Overnight Protocol 2026-11-06/` was PF 0.91, -5.1R). 3l5YrQl9mnk (2026-11-18) ex-market maker's OVERNIGHT strategy "survives every test" (stocks). Check whether an index version applies (our Nasdaq Overnight was PF 0.95).
- [x] E9. (DONE 2026-12-09 REJECTED: USTEC +52.5R PF 1.04, 24 trades/month, OOS -43.8R, random sides as good; US500 / US30 lose; `NQ Two Timeframe Breakout Raw 2026-12-09/REPORT.md`) 0ZM_NRyNvgQ (2026-10-10) member's two-timeframe breakout for index futures: NQ $32,754 with 1 micro 2021-25; then 2020 / 2026 unseen + coin flip.

**E-2. Medium priority**
- [x] E10. NOT TESTED 2026-12-21 (transcript read: the published rules lose in his own test, 3,913 trades 38% win at 1:1.5; reversion part never pays). qj89F72wY1g JJ Simon "fair price theory" (prop futures; tested with Tradeify rules).
- [x] E11. NOT TESTED 2026-12-21 (transcript read: H4 profit = Nasdaq rally, S&P lost, without Nasdaq 15% of random entries match). i_mNexA_9TU Tori Trades trendline breaks, 10 futures, 4-hour chart.
- [x] E12. NOT TESTED 2026-12-21 (transcript read: best of 8,700 backtests + look-ahead bug; random twins win 55% vs 54%). haHLNEa-r_Y market structure (8,700 versions, 72% win, +957%; Dukascopy data).
- [x] E13. YELLOW (owner 2026-12-23). FINISHED 2026-12-22 (`Nasdaq Wide Yesterday Morning Raw 2026-12-21/REPORT.md`): MAIN +38.1R PF 1.26 7/month, beats both controls, random entry p 0.01, 2x cost +35.5R; fails only MC randomize (16.4%). Owner to tag. Earlier: STOPPED by the owner 2026-12-21 after 2 of 5 runs (`Nasdaq Wide Yesterday Morning Raw 2026-12-21/`: buy USTEC 10:01-12:00 NY if yesterday range > 1.2x 20-day median; MAIN 627 trades +43.8% PF 1.25 eqDD 12.7% vs every morning 1,893 trades -24.0% PF 0.94; controls / MC / report not run - lead, not evaluated). Kztnv63U6AE AI-found conditional morning setup on Nasdaq (holdout tested).
- [ ] E14. LteukeidgbQ 8:30 news releases (210 events, 10 futures): relevant to the news engines (see F: gold straddles fail on real fills).
- [x] E15. DONE 2026-12-22 (`TTrades Fractal Raw 2026-12-22/REPORT.md`): Python replay USTEC from 2020: 460 trades -90.3R PF 0.73, win 27% (2R needs 33%). REJECTED.
- [x] E16. DONE 2026-12-22 (`CRT 167k Versions Raw 2026-12-22/REPORT.md`): his 2 gold leads on Exness XAUUSD from 2020: 9 AM sweep -6.1R PF 0.97, 6 PM Asia -91.7R PF 0.76 (only 2024-26 positive). REJECTED; all 4 CRT versions tested lose.
- [ ] E17. Prop-firm simulators, for our method: kDFD_5CGT0U (1.4M Topstep 50K accounts); Y8Y_fjHFJoM (Topstep / Apex / MFFU / TPT, 63 strategies).
- [ ] E18. Others:
  - RED (owner 2026-12-23). OFNHxTLYOoc one simple rule across markets; DONE 2026-12-23 Python (`One Simple Rule Raw 2026-12-23/REPORT.md`): monthly price > 12-month SMA, 3-9 trades in 7 y, swap eats the index gains (US500 -0.7R, USTEC +17.5R net), gold +45R, ETH +483R; no stop -> not for the profile.
  - rSLZ401ijMM S&P overnight vs intraday; NOT TESTED 2026-12-23 (his verdict: not tradeable; our CFD Nasdaq Overnight PF 0.95).
  - jFa6u-7E10U first hour vs rest of day; DONE 2026-12-23 Python (`First Hour Follow Raw 2026-12-23/REPORT.md`): USTEC follow +73.7R PF 1.13 (below gate), US500 PF 1.06, US30 1.00.
  - 2xy1bswjIyQ / p91tD0eNbSo ETH 30-day trend; DONE 2026-12-23 native MT5 (`ETH 30 Day Trend Raw 2026-12-23/REPORT.md`): long/flat +523.7R +4,075% PF 3.45 90 trades eq DD 55.7% RAW PASS; long/short +610.8R, val 2024 flat; beats buy & hold + random. Owner to tag. Profile add (`Best 1-Step Add ETH Trend 2026-12-23/README.md`): guarded pass <=180 d 89.7 vs 90.1%, lost 5.2 vs 7.1%, median 68 vs 57 d; funded STOPPED by the owner; not built.
  - BwvE3TzwzXs volatility targeting;
  - SWu3f6ie5S8 trend following (only BTC vol-scaled survived; cf. our BTC TSMOM).

**E-3. Low priority / not testable on our setup**
- Stocks universe (no CFD equivalent):
  - TgTNbT3VYuE ORB on stocks in play;
  - zYPdFPufPic Ross Cameron;
  - AvEvODlOEPE Qullamaggie;
  - 0RRXFUA-72M exit rules;
  - KsymcEPU7hQ technical analysis.
- Order flow / tick data: -hlGLc144yk Andrea Cimi stop runs (real delta).
- Commodity curves: bueZxg43aHg basis-momentum.
- Crypto / other:
  - Iurt1sAB7HE cash-and-carry funding (see the crypto arbitrage plan);
  - mgnPaiba8_0 HFT;
  - Polymarket / Hyperliquid / 13F / Congress / Trump-post videos.
- Already covered by our studies:
  - ozTGbOYXVhE Revelio Turtle (= Turtle Breakout Raw 2026-10-22);
  - rnk-u1Wcn2A "Beat the Market" paper (= Noise Area Paper Raw 2026-12-04);
  - Q0mCcKr4o1Q / cB8MXmvEyZA ICT sweeps / Power of Three;
  - snZ89tkMFoA 90% 1-minute scalper.
- Older retail tests (2021-2024): Rayner Teo (Turtle, Bollinger 1689%, Stochastic 3588%, RSI-SMA, 88.89%, 1067%), Data Trader (MACD, Williams fractal, Stoch + RSI + MACD, 5-minute scalping), TradePro EMA / Stoch RSI / ATR, JPMorgan VIX / S&P, box theory, grid, Renko, Fibonacci intraday, Fear & Greed, short-term reversal, sell in May. Mostly crypto / stocks; test only on request.
