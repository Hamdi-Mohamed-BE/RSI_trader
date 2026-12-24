# NQ pre-market box optimisation (2026-12-23) - verdict: NO_IMPROVEMENT_AT_VALIDATION in both tracks, keep the raw versions
PLAN.md frozen first. Engine engine.py (numba, Dukascopy real-tick M1 bid/ask, parity with the raw replay: 1,741 trades +176.5R vs +176.4R; 895 trades +120.3R vs +119.9R).
Split (data_split): dev 2020-01-01 -> 2023-12-19, validation -> 2024-12-19, OOS -> 2026-12-19 (previously inspected). 4,219 configurations (2,111 per track incl. plateau
neighbours). SEARCH.json (every config's dev metrics in stage 1, finalists, top values), DIAG.json (diagnostic OOS / years / walk-forward), ledgers.npz, BALANCE.png.

Finalists (top 3 dev score, all plateau-pass 93-100% profitable neighbours):
- A1 = box 09:15-09:30, M5 close -> next open, signals to 12:00, stop other side of the box, 6R target, breakeven at +1R, exit 16:00, both sides, daily-trend filter (A2 = same with
  signals to 10:30, identical trades). A3 = box 09:15, stop order at the box edge, ATR(M5) x6 stop, 6R, breakeven +1R, long only, H1 EMA50/200 filter.
- B1 / B2 / B3 = box from 08:00 / 08:30 / 08:00, M5 close -> next open, signals to 10:00 / 10:00 / 10:30, stop at the box MIDDLE, 6R, no management, long only, 15m trend ON.
| Version | Trades (/month, /day) | All R / PF / DD | Dev R / PF | Val R / PF / DD | OOS R / PF / DD (diagnostic) | Last 12 m R |
|---|---|---|---|---|---|---|
| A raw plain box | 1,741 (20.8, 0.96) | +176.5 / 1.16 / 39.1 | +69.0 / 1.11 | +42.6 / 1.27 / 30.6 | +64.9 / 1.21 / 25.0 | +17.8 |
| A1 | 912 (10.9, 0.50) | +210.3 / 1.46 / 35.2 | +151.3 / 1.63 | +6.4 / 1.08 / 31.8 | +52.6 / 1.37 / 11.1 | +27.4 |
| A3 | 622 (7.4, 0.34) | +136.2 / 1.53 / 14.9 | +94.2 / 1.65 | +1.4 / 1.03 / 14.9 | +40.7 / 1.66 / 5.8 | +27.4 |
| B raw trend version | 895 (10.7, 0.49) | +120.3 / 1.21 / 28.9 | +53.2 / 1.17 | +37.3 / 1.43 / 19.4 | +29.7 / 1.17 / 13.7 | +26.4 |
| B1 | 442 (5.3, 0.24) | +144.6 / 1.51 / 15.4 | +132.4 / 1.84 | +5.5 / 1.13 / 11.4 | +6.8 / 1.08 / 15.4 | +17.9 |
| B2 | 466 (5.6, 0.26) | +171.6 / 1.55 / 14.0 | +146.1 / 1.87 | +11.5 / 1.23 / 11.2 | +14.0 / 1.15 / 14.0 | +22.0 |
| B3 | 476 (5.7, 0.26) | +153.4 / 1.50 / 14.7 | +127.6 / 1.76 | +15.0 / 1.31 / 9.9 | +10.8 / 1.12 / 14.7 | +21.1 |
Validation rule (frozen): a finalist must beat its raw version's validation R / DD (A raw 1.39, B raw 1.92). Best finalists: A1 0.20, B3 1.51 -> NO_IMPROVEMENT, raw stays.
Walk-forward (3 y train / 1 y test, pre-OOS, 2 folds, 2,000 blind runs): A FAIL (p 0.50, chained +29.0R), B PASS (p 0.088, chained +36.4R, 2/2 folds positive).
Years (R): A1 +33.4 / +32.1 / +43.5 / +39.1 / +12.9 / +22.7 / +26.6 (2020-26); B2 +16.6 / +46.6 / +29.5 / +58.1 / +8.3 / -10.4 / +22.9; raw A -17.1 / +12.8 / +50.2 / +28.1 /
+40.5 / +47.5 / +14.6; raw B -17.6 / +25.3 / +5.2 / +47.4 / +34.1 / +4.6 / +21.3.
Reading: the dev search found big dev gains (PF 1.6-1.9) that shrank to PF 1.03-1.31 in validation; most of the all-period lead of the finalists was made in the development years
they were fitted on. A1 / A3 did well in the OOS diagnostic (PF 1.37 / 1.66, smaller DD) but failed validation and the track A walk-forward; seen after the decision, they
cannot be promoted without a new pre-registered test. Native MT5 confirmation still pending (tester Friday problem). Nothing installed or pushed.

## Native MT5 confirmation (2026-12-23, compare_native.py -> NATIVE_COMPARE.json)
Exness USTEC could not be used this week: the tester applies the broker's CURRENT Christmas session table to all history (every Friday closed, Thursday closed from
21:00 UTC; check run native/nw-USTEC-FRI_CHECK-all: 0 Friday trades, every Friday entry "Market closed", one Thursday exit failed and retried 1.4 M times).
Custom symbol USTEC.dkm1 (Scripts/CalyxDuka/ImportNQM1.mq5): Dukascopy M1 bid bars + per-bar spread, Exness USTEC contract specs, 00:00-24:00 sessions, NO commission;
EA `EA/NQ Box Research EA.mq5` (0/0), Model 1 (M1 OHLC), $10k, $100 risk per trade (1R), 2020-01-01 -> 2026-12-19. First import used tick_volume 1 per bar: the tester then
makes one tick per bar and skips highs / lows (+85R too good, 89 trades with opposite outcome) -> INVALID, kept in native-dkm1-INVALID-tickvol1/; re-imported with tick_volume 20.
| Version | MT5 trades (/month, /day) | MT5 R / PF / DD | Python R / PF / DD | Same days | MT5 dev / val / OOS R |
|---|---|---|---|---|---|
| A raw plain box | 1,740 (20.8, 0.96) | +203.9 / 1.18 / 36.5 | +176.5 / 1.16 / 39.1 | 1,740 of 1,741 | +84.6 / +45.7 / +73.5 |
| B raw trend | 895 (10.7, 0.49) | +136.0 / 1.24 / 26.5 | +120.3 / 1.21 / 28.9 | 895 of 895 | +60.5 / +39.0 / +36.5 |
| A1 | 912 (10.9, 0.50) | +222.4 / 1.50 / 33.5 | +210.3 / 1.46 / 35.2 | 912 of 912 | +160.0 / +7.5 / +54.9 |
| B2 | 466 (5.6, 0.26) | +179.0 / 1.59 / 13.5 | +171.6 / 1.55 / 14.0 | 466 of 466 | +151.1 / +12.7 / +15.2 |
MT5 is +0.013-0.018R per trade better on the same trades = the commission the custom symbol does not charge (Python 0.62 pt per lot round trip, median 0.014R).
Verdict unchanged: in MT5 too the finalists fail the validation year (A1 +7.5R vs raw +45.7R; B2 +12.7R vs raw +39.0R). Raw versions stay.
