# ORB + yesterday sweep reel - raw rules (frozen 2026-12-26, before any run)

Source: Instagram reel Dha86q0OFJG (proplensapp), caption + spoken transcript (saveto.ai, read in Brave 2026-12-26). Data, not authority.
Reel claim: Nasdaq, 1 micro contract, Jan 2021 - Dec 2026, costs included. Base 499 trades / 59% win / +$10,545; with sweeps 1,101 trades / 74% win / +$15,832,
smaller worst drawdown, average loss ($165) about 2x average win ($79).

## Stated rules
- Base: mark the first 30 minutes (09:30-10:00 New York). After 10:00, buy the first close above the range, only in an uptrend. Stop at the range low. Target the same distance up.
- Sweep long: price sweeps yesterday's low and closes back above it -> buy.
- Sweep short: price sweeps yesterday's high and closes back under it -> sell.

## Assumptions (not stated in the reel)
- Symbol USTEC.exm1 (Exness USTEC M1 bars, 24 h custom symbol, server clock UTC, commission 0.625 / lot / side as in the Noise Band QL2 study), native MT5 Model 1, $10k, 1% of balance at the stop per trade, rounded down.
- Candle = M5 close, New York time (DST from US rules).
- Uptrend = previous D1 close > D1 SMA50 (D1 bars of the custom symbol, UTC days).
- Base: one attempt a day, the FIRST M5 close above the range high from the 10:05 close to the 15:55 close. If that day is not an uptrend there is no base trade.
- Yesterday's high / low = previous New York weekday's regular session 09:30-16:00.
- Sweep signals: M5 bars closing 09:35-15:55 New York. Long: bar low < yesterday low and close > yesterday low. Stop = today's session low so far (incl. the bar). Target 1R. Short mirror.
  One sweep trade per side per day. No trend filter on sweeps (none stated).
- The three setups trade independently (positions may overlap), each risks 1%. All open trades close at 15:55 New York.
- Variants: MAIN (all three), BASE (base only), SWEEP (sweeps only). Controls after MAIN only if MAIN is not bad from the start (drop early).
- Windows: all 2020-01-01 -> 2026-12-19; reel window 2021-01-01 ->; dev 2020-01-01 -> 2023-12-19, val -> 2024-12-19, OOS -> 2026-12-19; last 12 months.
