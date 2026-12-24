# Turnaround Tuesday DE40 with a protective stop (frozen 2026-12-22, before any run)

Owner 2026-12-22: saved profile idea "Core 7 + USDJPY G7 + Turnaround Tuesday" - TT needs a stop so the guarded FTMO build can run it (the guard refuses positions without SL).
Base rules unchanged from `DE40 Turnaround Tuesday Raw 2026-12-21/RULES.md` (Monday 02:05-15:55 NY buy the first time bid < D1 SMA(40), $10k notional, close Tuesday 15:55 NY).

## Change (one input, declared before any run)
- MAIN: stop loss at entry (ask) - 2.0 x D1 ATR(14) of completed daily bars, rounded down to the tick. No target. A stopped trade is not re-entered that day.
- Sensitivities (reported, NOT chosen from): 1.5 x ATR and 3.0 x ATR. STOP0 = v1.10 with no stop (must reproduce the raw v1.00 trades from 2020).
- 1R = the initial stop risk in USD (entry - stop) x volume x USD per point.
- EA `EA/Turnaround Tuesday Stop Research EA.mq5` v1.10 (input InpStopATR, default 0 = v1.00 path).
- Exness DE30, native Model 4, 150 ms, $10,000, 2020-01-01 -> 2026-12-19 (owner rule: new tests start 2020). Windows: data_split (dev / validation / last two years OOS).

## Use
MAIN goes into the profile study `Best 1-Step Core 7 Plus Stop 2026-12-22/` only if it keeps PF >= 1.15 and development and validation R > 0. No optimisation of the multiple.
