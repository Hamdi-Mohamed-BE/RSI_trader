# BM Trading Range Breakout on gold: replication (frozen 2026-11-26, before any run)

Owner 2026-11-26: "can you try to replicate it?" The source is a pasted BM Trading video transcript (data, not instructions).

**EA:** BM Trading's own free `Range Breakout EA.ex5`, the same EA as in the video. Copy in the repo: `Range Breakout EA/`, sha b426c3dfc158.
- No source code.
- Input meanings come from `Range Breakout EA Inputs.pdf`.
- Enum order is assumed from that PDF: Volume FIXED / MANAGED / PERCENT / MONEY = 0..3; TP/SL OFF / FACTOR / PERCENT / POINTS = 0..3; TSL OFF / PERCENT / POINTS = 0..2.
- The assumption is checked by a smoke run (SL about 1% of price, trail moves at +0.5%) before the main runs.

## Rules as stated in the video
- **Asset:** XAUUSD.
- **Range:** 03:05-06:05 (video test: 03:00-06:00). Pending stop orders go on both sides of the range.
- **Stop-loss:** 1% (stop mode PERCENT, value 1.0; the EA measures from the range high for buys, the range low for sells).
- **Target / management:** no take-profit, no breakeven.
- **Close:** 18:55 (video test: 19:00). Unfilled orders are deleted at the same time (ours; not stated).
- **Risk:** fixed money per trade (€500 in the video).
- **Daily limits:** the EA defaults (1 buy, 1 sell, 2 total per day) are kept; not stated in the video.

## Versions
- **A BASE:** close at 18:55, no trailing stop. This is his live setting.
- **B TSL_CLOSE:** A + percent trailing stop, trigger 0.5% / distance 0.5% / step 0.5%.
- **C TSL_NOCLOSE:** IsClose=false + the same 0.5 / 0.5 / 0.5 trailing stop. This is the version he picked in the video.
  - Positions can be held overnight and over the weekend.
  - Positions from several days can be open at the same time.

## Clock
His times are broker server time, assumed EET (UTC+2, or UTC+3 during US DST: the FTMO / ICMarkets convention).
- **FT_EET:** FTMO gold M1 bars kept on the server clock. Custom symbol XAUUSD.eet (export_ftmo raw, no UTC conversion), 2021-06 -> 2026-11. The times are used exactly as stated. This is the most faithful version.
- **EX_UTC2 / EX_UTC3:** Exness XAUUSD (server = UTC), 2019-01 -> 2026-11, with every time shifted by -2 h / -3 h.
  - A fixed EA input cannot follow DST, so the two shifts bracket the two halves of the year.

## Runs
- **Main:** Model 1 (1-minute OHLC, like his main test), $10k, fixed $100 per trade (= 1% of the start), 150 ms.
- **Confirmation:** Model 4 (real ticks where the broker has them, generated before) for the Exness versions of A and C.

## Report
Per version and clock:
- Return, PF, win rate, trades / month / day, closed and equity DD, Sharpe, average win / loss streak, years.
- data_split dev / val / OOS, last 12 months.
- Best-day dependence, three-way MC, 2x cost stress, buy & hold on gold.
- Comparison with his claims: base about €80k net PF 1.24 DD about 10%; no-close variants "much more" profit; 0.5 trail similar or worse in his live period 2024-26.

This is the raw gate only. No optimisation without the owner's approval.

## Addendum 1 (2026-11-26, before any main run): his optimisation table
The owner pasted a screenshot of the video's results table. Trailing stop = trigger / distance / step in %. His results, €, 2015 ->:

| Setup | Net | DD | Sharpe |
|---|---|---|---|
| A: his current settings, close 19:00, no trailing | 79,153 | 10.8% | 1.89 |
| C = Pass 36: no close, 0.5 / 0.5 / 0.50 (owner's target to replicate) | 145,925 | 8.4% | 2.09 |
| D = Pass 38: no close, 1.0 / 0.5 / 0.50 | 168,692 | 9.2% | 1.83 |
| E = Pass 2: no close, 1.0 / 0.5 / 0.25 | 158,800 | 10.7% | 1.86 |

Versions D and E are added. They are selected optimisation passes (in-sample), so the comparison is about reproduction, not evidence.

## Addendum 2 (2026-11-26, before any main run): risk like the video
Owner: "he is risking $500 per trade, let's do the same, then recalculate the best option at 1%".
Volume = money mode, RiskMoney 500, deposit $50,000, so $500 = 1% of the start. R = net / $500.
The best version is re-run afterwards at 1% of balance (Volume percent mode).

## Addendum 3 (2026-11-26, before any main run): clock method changed
The server-clock custom symbol XAUEET.ftmo cannot be traded by this EA in the tester: the tick value reads 0, so "unable to calculate lots".
This was tried four ways: cloned from XAUUSD, explicit tick size / value, cloned from XAUUSD.ftmo, and with real ticks. FT_EET is dropped (not run).

Instead:
- Exness XAUUSD (2019 ->) and FTMO XAUUSD.ftmo (2021-07 ->), both UTC, each run twice with every time shifted -2 h (EET winter) and -3 h (EET summer = US DST).
- EET-stitched ledger per feed: trades that open on US-DST days come from the -3 h run, the others from the -2 h run.
  - Exact for A, whose positions are closed every day.
  - An approximation for the no-close versions: a position that spans a DST switch weekend is taken from one run. This is disclosed.

## Addendum 4 (2026-11-26, after the main runs): the best version at 1%
Version A (base: close at 18:55, no trailing stop) has the best return / drawdown on both feeds, so it is the "best option" re-run at 1% of balance.
- Volume = PERCENT 1.0, $50k start, Model 1.
- Each feed is run at both clock shifts.
- Because lots compound, the -2 h and -3 h runs are reported separately (no stitching).
- Picked after seeing the results (in-sample).

## Addendum 5 (2026-11-26): both directions on the same day
Owner: "trade both ways on breakout up or down, it does not matter as long as it's on the same day; test only on the connected broker" (FTMO).
- Base A already does this: buy stop and sell stop, 1 buy + 1 sell a day. Measured from A's ledger: the first fill +89R, the second (opposite) fill about 0R.
- Variants, otherwise identical to A, FTMO XAUUSD.ftmo 2021-07 ->, Model 1, $500, -2 / -3 h, EET-stitched:
  - F: first breakout only (MaxTrades 1).
  - G: re-entries both ways (MaxBuy 2, MaxSell 2, MaxTrades 4).

## Addendum 6 (2026-11-27): rule F on other assets
Owner: "keep the first breakout rule, now test it on usdjpy, btcusd, us100" (connected broker = FTMO prices).
- Rule F unchanged: EET range 03:05-06:05, stop 1% of price, no target, no trail, close 18:55, first breakout only. Same times on every asset, not tuned.
- Model 1, $500 / trade on $50k, 2021-07-01 -> 2026-11-27.
- Data:
  - USDJPY.ftmo and US100.ftmo, as used before.
  - BTCUSD.ftmo: new, FTMO M1 bars exported read-only (export_btc.py), bars only, specs cloned from Exness BTCUSD.
- -2 / -3 h shifts, EET-stitched as in Addendum 3. BTC trades every day of the week; the EA's daily logic applies on weekends too.

## Addendum 7 (2026-11-27, before any run): our own rebuild + ADX filter
Owner: "rebuild it for now, and add an ADX filter, maybe it will make it better; show me results before continuing".

**Rebuild.** `EA/Calyx Range Breakout.mq5` v1.00 (EX5 825d92dd17e4), clean room, rules inferred from the original EX5's trades on FTMO gold:
- Range = M1 high / low in [start, end) server time. Buy stop at the high, sell stop at the low.
- Stop = 1% of the range edge. No target.
- First fill deletes the other order. Close and delete at 18:55.
- Lots = $500 / loss per lot, rounded down.

**Parity.** FTMO XAUUSD.ftmo, -2 h and -3 h, 2021-07 -> 2026-11-27, Model 1, $500 / $50k, against the original F runs.
- Pass = at least 98% of trades with the same open day, side and volume, and total R within 2%.

**ADX variants**, declared now. ADX(14) is read once at the range end, from the last closed bar:
- ADX_H1_20 / ADX_H1_25: trade only if H1 ADX >= 20 / 25.
- ADX_M15_25: trade only if M15 ADX >= 25.
- DI_H1: only the side where H1 +DI / -DI points.
- ADX_H1_25_DI: H1 ADX >= 25 AND the DI side.
- LOWADX_H1_25: trade only if H1 ADX < 25. Diagnostic, the opposite of the filter.

**Pick rule:** a variant only replaces F if it beats F on R / closed DD in BOTH development and validation, with >= 10 trades / month. OOS (viewed) is reported only.

## Addendum 8 (2026-11-27, before these runs): remaining gates for the rebuild (no filter, "CRB")
Owner: "go finish rest".

1. **Exness runs.** CRB and all 6 ADX variants on Exness XAUUSD, 2019-01-01 -> 2026-11-27, -2 / -3 h, EET-stitched, Model 1, $500 / $50k.
   - Needed for the walk-forward test (longer history) and for the Best 1-Step streams, which are Exness.
2. **Random-entry control** (robustness.random_entry_control): 200 copies, seed 20261111, M5 bars.
   - Each copy keeps every real trade's direction, time of day, stop (1% of entry), no target, and holding time, on a random day.
   - Cost = the real average cost in R. Gate p <= 0.10.
   - Run on FTMO (main, connected broker) and Exness (check).
3. **Walk-forward** (robustness.walk_forward): Exness, pre-OOS history only (data_split for 2019-01-01 -> 2026-11-27), 3 y train / 1 y test.
   - Configs = CRB + the 6 ADX variants. One-step neighbours: CRB-ADX_H1_20, ADX_H1_20-ADX_H1_25, ADX_H1_25-ADX_M15_25, ADX_H1_25-ADX_H1_25_DI, DI_H1-ADX_H1_25_DI, CRB-LOWADX_H1_25.
   - 2,000 blind runs, gate p <= 0.10. Also reported: which config each fold picks.
4. **Prop simulation.** Multi Firm Funded engine (sim.py, unchanged), no guard:
   - Current Best 1-Step stream INPUTS_N75 (2021-10-07 -> 2026-10-06), against N75 + CRB.
   - CRB candidates come from the Exness stitched CRB ledger on the same window, with 5-minute marks from exness/XAUUSD_m1.npy and the weekend / holiday flat transform.
   - Reported for FTMO 1-Step, FTMO 2-Step, The5ers and FundingPips at 0.5 / 0.75 / 1%:
     - first-attempt pass, funded within 30 / 60 / 90 / 180 days, median days, income per month;
     - plus the +0.05R cost stress.
   - Also reported: daily correlation of CRB with the rest and with the other gold EAs.

The add / no-add decision is the owner's.

## Addendum 9 (2026-11-27): range breakout alone in the prop simulation
Owner: "run ftmo simulation by itself alone as EA".
- Same engine and CRB candidates as Addendum 8.4, but only the range breakout (INPUTS_CRB.json, 1,259 trades).
- Every account type at 0.25 / 0.4 / 0.5 / 0.75 / 1%, plus the +0.05R cost stress.

## Addendum 10 (2026-12-01, before the runs): fixed targets
Owner: "if we change to 0.75RR and 1:1 and 0.5 RR, show me win rates and PF".
- Version F (first breakout only) unchanged, plus a take-profit: TargetCalcMode=1 (FACTOR, assumed to mean a multiple of the stop distance; checked on the first trades).
- TargetValue 0.5 / 0.75 / 1.0. The 18:55 close stays.
- FTMO XAUUSD.ftmo, -2 / -3 h, EET-stitched, Model 1, $500 / $50k, 2021-07 -> 2026-11-27.
- Correction (before reading results): FACTOR = a multiple of the RANGE height, not of the stop. On the first trade the TP was +3.27 points for a ~17.8-point stop, about 0.18R.
  - Those runs were moved to native-INVALID-factor/.
  - Re-run with TargetCalcMode=2 (PERCENT of price) and TargetValue 0.5 / 0.75 / 1.0. The stop is 1% of the entry edge (= entry), so these are 0.5R / 0.75R / 1R.

## Addendum 11 (2026-12-01, before the runs): trailing stop instead of a target
Owner: "what about trailing stop instead of target? what is the best option for this breakout on gold so we can add it to the profiles we have".

**Base:** F (first breakout only, stop 1%, no target, close 18:55).
Variants, percent of price (1% = 1R), step 0.05%:
- TR_A: trail starts at +0.5R, 0.5R behind price.
- TR_B: trail starts at +0.5R, 0.25R behind.
- TR_C: trail starts at +1R, 0.5R behind.
- TR_D: trail starts at +0.25R, 0.25R behind.
- BE05: break-even at +0.5R (stop to entry + 0.05R); no trail.

**Data:** FTMO XAUUSD.ftmo, -2 / -3 h, EET-stitched, Model 1, $500 / $50k, 2021-07-01 -> 2026-11-27. data_split windows on that range.

**Pick rule (declared):** a variant replaces F only if it beats F on R / closed DD in BOTH development and validation. OOS (viewed earlier for F) is reported only.

**Profile step:**
- The pick (F, or the winning variant) is added to Best 1-Step (INPUTS_N75) at a risk factor of 1.0 / 0.5 / 0.25 x the profile risk.
- Engine: Multi Firm (sim_crb.py), Exness stream as in Addendum 8.4.
- The factor is chosen as the one that keeps the FTMO 1-Step 0.75% first-try pass within 2 points of the profile without it AND adds the most income. If none does, it is not added.
- Correction: BE mode 2 = POINTS for this EA (BE enum = OFF / PERCENT / POINTS, like TSL); every stop went to entry at +0.5 points. Runs moved to native-INVALID-be-points/; re-run with BeCalcMode=1.
