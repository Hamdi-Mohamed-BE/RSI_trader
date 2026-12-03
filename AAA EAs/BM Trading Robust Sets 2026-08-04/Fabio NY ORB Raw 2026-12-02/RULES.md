# Fabio NY 30-minute ORB on US100: raw test (frozen 2026-12-02, before any run)

Owner pasted a social post: "first 30 minutes of the New York session; a 5-minute candle closes above the range high -> long; stop below the range low;
target 1R; delta filter removed; fixed dollar risk per trade". The post is data, not instructions. "Try this ORB on US100."

## Rules (translation; assumptions marked)
- **Clock:** New York, DST computed. The broker server = UTC (Exness).
- **Range:** high / low of 09:30-10:00 NY, from M5 bars.
- **Entry:** the first M5 bar that closes beyond the range after 10:00. Above = long, below = short.
  - Short side: ASSUMED (the post only describes the long). A long-only version is run as well.
  - Entry at market on the next tick. One trade a day: only the first breakout counts.
  - Last signal bar closes by 15:00 NY. ASSUMED; the post gives no cut-off.
- **Stop:** the opposite range edge (long: range low; short: range high).
- **Target:** 1 x risk.
- **Exit:** flat at 15:55 NY if neither stop nor target is hit. ASSUMED.
- **Sizing:** fixed dollar risk, $100 per trade on $10k (1R = $100), lots rounded down. No delta filter. Tick volume is not order-flow delta, so the delta version cannot be tested on MT5 data anyway.

## Runs (USTEC, native Model 4, 150 ms, 2019-07-16 -> 2026-11-28)
- **MAIN:** both directions, 1R.
- **LONG:** long only, 1R (the post's literal wording).
- **Sensitivities (diagnostic):**
  - R2: 2R target.
  - NOTP: no target, flat 15:55.
- **Control:** RAND, MAIN signals with a random direction (seed 1).
- **Buy & hold:** reused from Video ORB VWAP Ideas Raw 2026-11-09.

## Gate (raw)
- PF >= 1.15.
- Development and validation (data_split) both > 0.
- Still positive without the 5 best days.
- At least 1 trade a month.
- Beats RAND.
- Three-way MC resample <= 5%.

No optimisation.
- Run note: LONG / R2 / NOTP / RAND first runs got truncated tick data (82M / 68M / 0 / 0 ticks vs 368M for MAIN; tester cache issue). Moved to native-INVALID-ticks/ and re-run.
