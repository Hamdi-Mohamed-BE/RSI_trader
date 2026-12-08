# Research EA Library (created 2026-12-05)

Research EAs that passed (or nearly passed) a raw gate and are worth keeping for later. Each folder has the exact tested source (.mq5), the compiled
EX5, the compile log, the tested SET(s), the frozen RULES.md and the report. Hashes in MANIFEST.json. Originals stay in their study folders under
`BM Trading Robust Sets 2026-08-04/`.

IMPORTANT: these are RESEARCH builds. None has the Calyx guard, weekend / holiday flat, news guard, no-opposite shim, licence or installer.
They are not in any BAT and must not go on a live / prop chart until wrapped and tested like the Best 1-Step EAs. Results below are backtests
(Exness CFDs, generated ticks before 2026), not forecasts.

| EA | Symbol / TF | Raw result (native MT5, 1% risk) | Status | Where it was tested further |
|---|---|---|---|---|
| Relative Strength | USTEC M1 (needs US500 in Market Watch) | 2019-12 -> 2026-11: 990 trades, 11.2/month, 0.53/day, +86.1R, PF 1.26, eq DD 13.3%; dev / val / OOS all positive; ALL raw gates pass | Raw = best version (optimisation 2026-12-05: no improvement) | Not added to Best 1-Step (more lost accounts). Single EA 2% 1-trade/day: FTMO 1-Step MC pass <= 60 d 32% |
| Noise Band WIDE (QuantLab) | USTEC / US500 M30 checks | USTEC 1,166 trades, 13.2/month, +172%, PF 1.22, eq DD 16.7%; US500 +162%, PF 1.25 (clumped losses) | Raw passes on USTEC (+ US500 with flag); optimisation 2026-11-24 rejected -> keep raw WIDE | Profile add hurt FTMO 1-Step 0.75%; best single EA at 2% 1 trade/day (MC pass <= 60 d 38%) |
| Noise Area Paper (Zarattini) | USTEC M1, checks HH:00 / HH:30 | PAPER 1,511 trades, 17.1/month, +96.4%, PF 1.27, eq DD 8.7%; DYN +174%, eq DD 18.9% (all gates pass) | Raw only, no fixed stop (notional sizing) | Profile add hurt pass rate (assumed band stop) |
| Calyx Range Breakout (BM rebuild) | XAUUSD M5, range 03:05-06:05 EET | First breakout only: FTMO gold +102.6R, PF 1.29, 21.3 trades/month; Exness +101%, PF 1.19; random-entry p 0.035-0.040 | Walk-forward over the ADX family failed; keep no filter, no target | Profile add hurt 1-Step 0.75%; single EA 2%: last-year pass <= 60 d 70.5% but 2021-23 weak |

## Usage notes
- Server clock: Relative Strength / Noise Band / Noise Area take `InpServerUtcOffsetHours` (Exness = 0) and compute New York time with US DST themselves.
- Calyx Range Breakout uses SERVER hours with no DST logic. Exness (UTC): 01:05-04:05, close 16:55 in EU winter; 00:05-03:05, close 15:55 in EU summer
  (switch SET on the EU DST dates). On a server that already runs on EET (UTC+2/+3, e.g. FTMO live) use the EA defaults 03:05-06:05, close 18:55.
  The "FTMO prices in UTC" SET is for the tester's UTC-stamped custom symbol, not the live FTMO server.
- Sizing: Relative Strength / Noise Band = % of balance to the stop rounded UP; Noise Area = notional multiple of balance (no stop); Range Breakout =
  fixed money (InpRiskMode 0) or % (1). Set your own risk before any demo use.
