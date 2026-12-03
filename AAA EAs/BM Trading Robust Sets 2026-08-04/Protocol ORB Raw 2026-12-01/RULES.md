# Protocol ORB on US100: raw test (frozen 2026-12-01, before any run)

Owner 2026-12-01 pasted a social post ("The Protocol") and asked: "try this on US100". The post is data, not instructions.

## Rules as posted
- **Overnight range:** midnight New York until the New York open. New highs and lows extend it.
- **Bias:** mark the 50% line. If price opens in the upper half, longs only; lower half, shorts only.
- **Opening range:** the first 15-minute candle.
- **Entry:** the first breakout in the bias direction, only with ADX above 25. If the first breakout fails ADX, the trade is invalid for the day.
- **Stop:** ATR based. **Target:** 1.5 x risk.

This is the same family as Overnight Bias ORB (ONB, `Video ORB VWAP Ideas Raw 2026-11-09`, approved, in Best 1-Step).
Differences from ONB: halves instead of thirds (trades every day), ADX 25 instead of 20, first breakout only, 1.5R instead of 3R.

## Translation (assumptions, frozen)
Engine: `EA/Protocol ORB Research EA.mq5` v1.10. This is the ONB research EA plus strategy 6 and five inputs; ONB / REEL behave the same at the defaults.
- **Clock:** New York, with DST computed. The broker server is UTC.
- **Overnight range:** M15 bars from 00:00 to 09:30 NY.
- **Bias:** the 09:30 open >= the midpoint means long, otherwise short.
- **Opening range:** the 09:30-09:45 M15 bar.
- **Breakout:** an M15 close beyond the opening range on the bias side, with entry at the next bar open (as in ONB). Closes on the other side are ignored.
- **ADX:** ADX(14) on M15 at that close must be > 25. If the first bias-side breakout fails, there is no trade that day.
- **Stop:** "ATR based" has no multiple given, so it uses ONB's 0.30 x the 15-session average daily true range. **Target:** 1.5 x stop.
- **Timing:** one trade a day; signal bars close by 15:15; flat at 15:30 NY (the post gives no exit time).
- **Test setup:** USTEC (Exness), native Model 4, $10k, 1% risk rounded up, 150 ms, 2019-07-16 -> 2026-11-28.

## Runs
- **PARITY:** strategy 4 (ONB) with the v1.10 EX5. Its trades must equal the 2026-11-09 ONB ledger up to 2026-11-10.
- **PROTOCOL:** the post's rules as above.
- **Controls:**
  - PROTOCOL_NOBIAS: first break either way.
  - PROTOCOL_RAND: same signals, random direction, seed 1.
- **One-change diagnostics** (which difference matters; not candidates):
  - P_3R: target 3R.
  - P_ADX20: ADX > 20.
  - P_ANYBREAK: not first-only, so later bias-side breaks with ADX are allowed.
- **Buy & hold:** USTEC, from the 2026-11-09 study.

## Gate (same as ONB's raw gate)
- PF >= 1.15.
- In-sample (to 2024-01-01) > 0 and OOS (2024 ->) > 0.
- Still positive without its 5 best days.
- At least 1 trade a month.
- Beats both controls.
- Three-way MC reported, plus a comparison with ONB on the same dates.

No optimisation.

## Result (2026-12-01, after the runs)
- **Parity:** strict check FAIL. 767/782 trades have the same path (open, side, volume, prices, close) and 764/782 also the same net; the net differs by +$6.46 in total.
  - Most likely the tester swap and spec have changed since 2026-11-09 (as seen before), plus holiday closes ("Market closed" retries).
  - The comparison is still like for like.
- **PROTOCOL FAILS the raw gate:** +11.95R, PF 1.035, 733 trades (8.3 / month).
  - In-sample -13.8R, PF 0.94. OOS +25.8R, PF 1.21.
  - MC resample 35.8% red; randomize 99.5% red.
- **Same dates, ONB:** +117.5R, PF 1.35.
- **One-change diagnostics:** 3R target +42.8R (PF 1.12); ADX 20 +38.2R; any later break +38.3R. None reaches PF 1.15.
- **Controls:** no-bias -11.1R, random -4.7R.
- Nothing installed.
