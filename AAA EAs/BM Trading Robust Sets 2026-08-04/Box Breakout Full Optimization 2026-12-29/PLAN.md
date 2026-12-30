# Full optimisation (pipeline stage 5 + 6, PIPELINE.md 5.2a two passes): NQ pre-market box + Gold Range Breakout
Frozen 2026-12-29 before any search result. Owner: "yes run full optimization on both" (after: NQ box was optimised 2026-12-23 without the full 5.2a exit grid;
Gold Range Breakout never optimised). Research only: nothing installed, no BAT / SET change.

## Data (owner rule: FTMO prices; Dukascopy only where FTMO has no / bad data)
- NQ: FTMO US100 M1 (bid OHLC + spread, CalyxFTMO2/US100_m1.bin) from 2021-09-15; Dukascopy USTEC M1 bid / ask (Reels Batch 2026-12-23/bars) before. Commission 0 (FTMO US100, measured).
  NY clock, NYSE holidays skipped, 13:00 NY exit cap on early-close days. Day grid 07:00-16:59 NY.
- GOLD: FTMO XAUUSD M1 (CalyxFTMO2/XAUUSD_m1.bin, spread x 0.001) except 2021 = Dukascopy (CalyxOOS/XAUUSD_duka2021_m1.bin; FTMO 2021 gold has bad spikes).
  Strategy clock EET = UTC+3 during US DST, else UTC+2 (as the EA). Day grid 00:00-23:59 EET, Monday-Friday. Commission $6 / lot round trip = 0.06 price units per oz.
- Entries at ask (long) / bid (short); stop before target inside a bar; gaps fill at the bar open; both stop levels in one bar -> MT5 M1 OHLC path (bullish bar O-L-H-C,
  otherwise O-H-L-C). Intraday only.

## Split (data_split.research_split('2020-01-01', '2026-12-19'))
Development 2020-01-01 -> 2023-12-19 (all search + plateau); validation 2023-12-19 -> 2024-12-19 (one pick); OOS 2024-12-19 -> 2026-12-19 ONCE, label PREVIOUSLY INSPECTED
(both EAs run live and their raw results were seen). Walk-forward = robustness.rolling_folds 3 y / 1 y inside 2020-01-01 -> 2024-12-19, 2,000 blind runs, p <= 0.10 and chained > 0.

## Tracks and raw versions
- NQ-A plain box: raw NQBOX = box 09:00-09:30, M5 close outside -> next bar open, signals to 10:30, stop other side, 3R, exit 16:00, both sides, 1 trade.
- NQ-B trend box: raw NQBOX_TR = NQBOX + 15m SMA50/200 trend filter (fixed ON in this track). Deployed Steady lane = 2026-12-23 finalist B2 (shown for reference only).
- GOLD: raw = live Gold Range Breakout: range 03:05-06:05 EET, buy stop at the high + sell stop at the low, first fill only, stop 1% of price, no target, close 18:55 EET.
Parity gates before any search (engine vs native FTMO-price MT5 runs, FTMO vs Exness All EAs 2026-12-26/native): GOLD raw vs range-breakout-gold-FTMO 2022-01-01 ->
2026-12-19 (2021 excluded: native used the bad FTMO 2021 bars), NQ B2 vs nq-box-b2-FTMO 2021-09-16 -> 2026-12-19: >= 95% same day + side, total R within 5%.

## Pass A - structure / timing (exits fixed at the raw exits)
- NQ (both tracks): box start 08:00 / 08:30 / 09:00 / 09:15 (box ends 09:30); signal M1 / M5 / M15; entry next-open after close / stop at the edge / retest limit;
  last signal 10:00 / 10:30 / 11:00 / 12:00; exit 12:00 / 14:00 / 16:00; direction both / long / short; filter none / H1 EMA50-200 / daily trend / vol high / vol low /
  box small / box large / skip big gap / skip Monday / skip Friday; trades a day 1 / 2.
- GOLD: range start 00:05 / 01:05 / 02:05 / 03:05 / 04:05 / 05:05 EET; range length 1 / 2 / 3 / 4 h; entry stop at the edge / M5 close -> next open / M15 close -> next open /
  retest limit; last entry 10:55 / 13:55 / 16:55 / until the close; close 12:55 / 15:55 / 18:55 / 21:55; direction both / long / short; trend none / 15m SMA50-200 /
  H1 EMA50-200 / daily (prior close vs SMA20); extra none / vol high / vol low / range small / range large / skip Monday / skip Friday; trades a day 1 / 2.
Stage 1 every value one at a time from raw; stage 2 full factorial of the best 2 values per dimension (raw value kept if in the top 2), by the score below.

## Pass B - full exit grid (dev only) on raw + the 20 best pass-A structures
Initial stop: other side of the box / box middle / M5 ATR14 x 2, 4, 6 / % of price 0.25, 0.5, 0.75, 1.0, 1.5. Target none / 0.5 / 1 / 1.5 / 2 / 3 / 4 / 6R.
Break-even none / +0.5R / +1R. Trail none / R-based 0.5, 1, 1.5R / daily ATR 0.25, 0.5, 1 / M15 ATR14 chandelier x 1, 2, 3 / EMA M5 20, 50, 120, M15 20, 50, H1 20, 50;
trail start entry / +0.5R / +1R. (Timing, weekdays and direction are pass-A dimensions.)

## Selection (unchanged from the 2026-12-23 NQ plan)
Score (development): mean of the PF rank and the R / closed-DD rank among configs with >= 5 trades / month and PF >= 1.10. Finalists top 3 per track over pass A + B.
Plateau: one-step neighbours (each dimension one value either side, trail type within its family) >= 70% profitable in dev, neighbour median PF >= 1.05.
Validation pick: best plateau-passing finalist by validation R / DD with R > 0 and PF >= 1.10 that beats the raw version's validation R / DD; else NO_IMPROVEMENT (raw stays).
Then OOS once side by side with raw; stage 6 on the pick: three-way MC, 2x cost, walk-forward (pass A + B family of the track), deflated Sharpe with the configuration count.
Every table: R first, trades, trades / month, trades / day. Native MT5 confirmation of a pick that uses exits the live EA cannot do = PENDING (EA change needed), stated.
