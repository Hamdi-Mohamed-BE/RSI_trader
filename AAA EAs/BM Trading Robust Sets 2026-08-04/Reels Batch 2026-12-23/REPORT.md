# Reels batch 2026-12-23 - raw tests (owner: "go through these one by one, extract all strategy ideas and rules, test them raw")
Reels downloaded with yt-dlp (download/), audio transcribed with faster-whisper small (transcript/), captions in download/*.info.json. Rules frozen from the reels before testing
(replay.py / EA docstrings). Window 2020-01-01 -> 2026-12-19. R first, then %. Not optimised.
Data: the MT5 tester treats every Friday as closed for gold / US indices this week (broker Christmas session table), so gold and Nasdaq were replayed in Python on
Dukascopy real-tick M1 bid/ask bars (bars.py; real spread) + Exness commission and swap measured from our ledgers; Bitcoin ran natively in the isolated MT5 tester
(Exness BTCUSD, Model 1, 150 ms). Python replays are not native MT5 results.

| Reel | Idea (rules) | Trades (/month, /day) | R | PF | Win | DD R | dev 20-23 / val 24 / oos 25-26 R | Last 12 m R | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| DfvH89vKJUW (Ticker-Trading) | NQ box: high/low 09:00-09:30 NY; first M5 close outside 09:35-10:30 -> enter; stop other side, 3R, out 16:00 NY | 1,741 (20.8, 0.96) | +176.4 | 1.16 | 34.6% | 39.1 | +74.3 / +40.5 / +61.7 | +17.8 | RAW PASS (with a warning) |
| same | + 15-minute SMA50 > SMA200 longs only, < shorts only (the reel's version) | 895 (10.7, 0.49) | +119.9 | 1.21 | 35.8% | 28.9 | +60.3 / +34.1 / +25.5 | +26.4 | RAW PASS |
| DhDX2sAxKUq (Pattern Exit) | Gold buy 13:30 NY every weekday, sell 08:20 NY next trading day, no stop (1R = 1% of price, 1x notional) | 1,761 (21.1, 0.97) | +33.5 (gross +91.0, swap+costs -57.4) | 1.07 | 52.8% | 47.5 | -26.5 / +16.6 / +43.4 | +6.8 | FAIL (dev negative) |
| DhOGpOGRZ13 (Pattern Exit) | BTC buy 21:00 UTC, sell 23:00 UTC, every day, no stop (native MT5) | 2,543 (30.4, 1.40) | +32.1 (+32%) | 1.05 | 49.4% | 48.0 | +1.7 / +22.8 / +7.6 | -15.3 | FAIL (2022 -35R, 2026 -17R, MC randomize 100% red) |
| DhQDuhXu_as (QuantLaunch) | Gold H4 close > previous H4 high -> buy next open, stop at the signal candle low, target 4R, one at a time | 491 (5.9, 0.27) | +40.3 (gross +89.6) | 1.10 | 23.8% | 66.4 | -42.4 / +24.6 / +58.0 | +11.8 | FAIL (dev negative, DD 66R) |
| DhRLMGrhoRz (Josh) | No rules: "prompt Claude to look for edges nobody else looks for" | - | - | - | - | - | - | - | nothing to test |

Years (R): NQBOX 2020 -17.1, 2021 +12.8, 2022 +50.2, 2023 +28.3, 2024 +40.5, 2025 +47.1, 2026 +14.6. NQBOX_TR -17.6 / +25.3 / +5.2 / +47.4 / +34.1 / +4.2 / +21.3.
BTC +13.3 / +18.6 / -35.2 / +5.0 / +22.8 / +24.8 / -17.2. Gold night +5.9 / -15.4 / -18.3 / +1.3 / +16.6 / +38.2 / +5.2. Gold H4 +12.4 / -7.3 / -18.4 / -29.1 / +24.6 / +51.2 / +6.9.
BTC controls (same rule, other hours): 13-15 UTC and 03-05 UTC lose the whole account (-100R); weekdays only +31.4R PF 1.07.

Nasdaq box gates (controls.py, CONTROLS.json): random entry (200 copies on random days, same minute / side / stop / 3R) p 0.01 (NQBOX) / 0.005 (TR); MC resample 0.5% red,
randomize 0% red; 2x costs +154.3R / +108.4R. WARNING: random SIDES (same minute and stop, coin-flip direction) gave +12.8 / +133.4R (NQBOX) and +10.9 / +6.6R (TR):
part of the plain box result is the 3R / time-exit structure in a rising Nasdaq, the trend version depends less on it. Holidays: NYSE holidays skipped, 13:00 exit on
early-close days (first run without it had one -7.5R Presidents' Day trade). Reel claim (trend version, futures 2016-, 1 pt cost): 1,371 trades, 37.3% win,
+0.17R, PF 1.26 -> ours +0.134R, PF 1.21, 35.8% win from 2020: largely reproduced.
Overlap with Best 1-Step (CORR_BH.json): daily corr NQBOX 0.42 with the profile (0.43 with Nasdaq 5M, 0.34 NEB, 0.26 ONB, 0.26 MOM); TR 0.32 (0.31 Nasdaq 5M).
Buy & hold, price only 2020 -> 2026-12: USTEC +218.7% (DD 37.7%), XAUUSD +141.7% (DD 38.7%); Exness long swap not included (large for both).
Not done: native MT5 confirmation of the Nasdaq box (tester Friday problem this week), walk-forward, profile simulation. Nothing installed or pushed.
