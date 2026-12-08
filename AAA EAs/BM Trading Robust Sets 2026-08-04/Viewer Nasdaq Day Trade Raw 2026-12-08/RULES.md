# Viewer Nasdaq day trade (Algovibes E1), RAW rules, frozen 2026-12-08 before any run

Owner: "E1 - start with this one" (RESEARCH PLAN E1). Source: Algovibes video vP9YNnrftiA (2026-12-06), rules as listed in the video
description (`source/video.description`; captions not fetched: YouTube 429). Research only.

## Claim (his rebuild on CME Nasdaq futures 1-minute bars, 2020-01 -> 2026-11-27, 1 tick slippage + commission)
- 1,020 trades, +197R, PF 1.40, every year positive; 2020-2025 +156R (the viewer's CFD test +154R).
- Random direction (100 runs): median +60R, best +131R. 80 settings all profitable (worst +120R). 1 point slippage per fill: +157R.
- Initial stop + exit 15:55 (no trailing stop): +270R, max DD 16R vs 21R.
- Other indices: S&P 500 +135R, Dow +47R, Russell 2000 -104R.
- 40% winners, median trade -0.44R, without the best 5% of trades -48R, longest losing streak 12, 304 days without a new high.

## Rules (5-minute candles, New York time). LONG; SHORT mirrored.
1. Close > SMA(16) of M5 closes, and the SMA is rising (SMA[1] > SMA[2]).                      (ASSUMED: simple average; "rising" = vs the previous bar)
2. Close > highest high of the previous 8 candles (bars 2..9).
3. Kaufman efficiency ratio over 20 candles > 0.40: |C[1] - C[21]| / sum |C[i] - C[i+1]|, i = 1..20.
4. Close above the noise band: upper = max(today's 09:30 open, prior 16:00 close) x (1 + sigma_t),
   sigma_t = mean over the last 14 sessions of |close at time t / that day's 09:30 open - 1| (time t = the bar's close time). (Zarattini / Aziz / Barbon 2024, as in our Noise Area EA)
5. Signal bar close time between 09:40 and 15:00 NY; market entry on the next tick.
6. Initial stop 2 x ATR(14, M5) from the entry price. Trailing stop 3.5 x ATR(14): after each closed M5 bar, stop = max(stop, highest high since entry - 3.5 x ATR); never loosened. (ASSUMED: high-based trail, current ATR)
7. Always flat at 15:55 NY. No target.
8. One position at a time; new entries allowed after an exit (no daily limit stated).                   (ASSUMED)
9. Risk 1% of balance to the initial stop, lots rounded UP (our standard), $10k, Exness USTEC CFD.

## Runs (native MT5 Model 4, 150 ms; isolated tester only)
- Data: Exness USTEC 2019-07-16 -> 2026-11-28 (data_split: OOS = last 2 years 2024-11-28 -> 2026-11-28, validation = prior 12 months, dev before). Ticks before 2026-01 are generated.
- MAIN; EXIT (no trailing stop, the video's better exit); RAND1 / RAND2 (random direction on every signal, same entries / stops); US500 and US30 MAIN (his index check).
- Gates (PIPELINE.md raw gate): PF >= 1.15, dev / val / OOS positive, random-entry control p <= 0.10, MC resample / randomize, cost stress 2x, best-5-days, buy & hold comparison (cache).
- Reported: trades, /month, /day, R, PF, win %, eq DD, Sharpe, years, controls. No optimisation without owner approval.
