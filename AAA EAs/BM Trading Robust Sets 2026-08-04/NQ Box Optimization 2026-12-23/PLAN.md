# NQ pre-market box optimisation, stage 5 + 6 (frozen 2026-12-23, before any search result)
Owner 2026-12-23: "run full optimizations on both as we agreed before; use dev period to find the best settings and validate on OOS; try trailing stops, filters,
everything possible; show best version of each vs raw". Raw study: `Reels Batch 2026-12-23/REPORT.md` (NQBOX +176.4R PF 1.16, NQBOX_TR +119.9R PF 1.21; both raw pass).

## Data split (data_split.research_split('2020-01-01', '2026-12-19'))
- Development 2020-01-01 -> 2023-12-19: all searches and plateau checks.
- Validation 2023-12-19 -> 2024-12-19: picks ONE finalist per track.
- OOS 2024-12-19 -> 2026-12-19 (last two calendar years): evaluated ONCE. Label: PREVIOUSLY INSPECTED (the raw study and the reel showed these years).
- Walk-forward: robustness.rolling_folds 3 y train / 1 y test inside 2020-01-01 -> 2024-12-19 only, 2,000 blind runs, gate p <= 0.10 and chained total > 0
  (fold "trades" = day totals of the config).

## Data / engine
USTEC Dukascopy real-tick M1 bid + ask bars (`Reels Batch 2026-12-23/bars/`), NYSE holidays skipped, 13:00 exit cap on early-close days, commission 0.62 pt per trade,
entries at ask (long) / bid (short), stop first inside a bar, gaps fill at the bar open. Intraday only (every trade ends by its exit time).
Parity gate before any search: the engine's raw NQBOX and NQBOX_TR must equal replay.py (same trades, total R within 0.5R).
Native MT5 confirmation of the final versions is PENDING (the tester treats Fridays as closed for US indices this week); results are Python tick replays.

## Tracks
- Track A = plain box: the 15-minute SMA50/200 filter is OFF and not searchable. Raw = NQBOX.
- Track B = trend version: the 15-minute SMA50/200 filter is ON and fixed. Raw = NQBOX_TR.
Every other dimension is searched identically in both tracks.

## Search space
| Dimension | Values (raw in bold) |
|---|---|
| Box start (box ends 09:30 NY) | 08:00, 08:30, **09:00**, 09:15 |
| Signal timeframe (close outside the box) | M1, **M5**, M15 |
| Entry | **next bar open after the close**; stop order at the box edge (no close needed); retest limit at the box edge after the close |
| Last signal time | 10:00, **10:30**, 11:00, 12:00 |
| Initial stop | **other side of the box**; box middle; M5 ATR14 x 2 / 4 / 6 |
| Target | 0.5 / 1 / 1.5 / 2 / **3** / 4 / 6 R; none |
| Management | **none**; breakeven at +1R; ATR trail (M5 ATR14) x 2 or x 4 from +1R; x 3 from +0.5R |
| Exit time | 12:00, 14:00, **16:00** NY |
| Direction | **both**, long only, short only |
| Extra filter | **none**; H1 EMA50/200 trend; daily trend (prior RTH close vs SMA20); volatility high / low (daily RTH ATR14 vs its 100-day median); box small / large (box height / ATR vs 100-day median); skip big gaps (\|09:30 gap\| > 0.5 ATR); skip Monday; skip Friday |
| Trades a day | **1**; 2 (a new signal after the first trade ends, either side) |
Stage 1: every value of every dimension from the raw base (one at a time). Stage 2: full factorial of the best 2 values per dimension (raw value kept if it is in the
top 2). Every configuration is counted (SEARCH.json).
Score (development): mean of the PF rank and the R / closed-DD rank among configs with >= 5 trades / month and PF >= 1.10. Never return alone.
Finalists: top 3 by score. Plateau: one-step neighbours (each dimension one value either side) >= 70% profitable in development, neighbour median PF >= 1.05.
Validation pick: best plateau-passing finalist by validation R / DD with validation R > 0 and PF >= 1.10, and it must beat the raw version's validation R / DD;
otherwise NO_IMPROVEMENT and the raw version stays.
OOS once: side by side with raw on every window (R first, then %, trades / month / day).
Stage 6 on each final: three-way MC, random-entry control (200 copies), 2x cost, walk-forward, deflated Sharpe with the configuration count, buy & hold.
