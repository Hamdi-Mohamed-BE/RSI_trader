# Steady full optimisation (frozen 2026-12-30, before any result)

Owner 2026-12-30: "full optimize all EAs in the steady profile for now and recommend what to apply for each one". PIPELINE.md stage 5 incl. the mandatory
5.2a exit + timing grid (two passes), stage 6 checks on the pick. Research only: nothing installed, no SET / BAT changed by this study.

## Roster (Packages/Steady12 FIRM-STEADY12-20261229-NAS14, 14 charts)
Nasdaq 5M, USDJPY London, US100 Selective ORB V3, XAU RSI VWAP, ORB VP Volume Confirmed, Overnight Bias ORB, Gold Breakout QL (Together), Morning Momentum,
USDJPY Gotobi, Nasdaq Efficiency Breakout, Gold Donchian Scalper, Gold Range Breakout, NQ Box B2, BTC Gold Breakout. Package EX5 + inputs unchanged.

## Data (FTMO prices = source of truth; stitched where FTMO data is missing or bad)
- US100: US100.h20 (Dukascopy until 2021-09-20 shifted to the FTMO level, FTMO after), native runs 2020-01-01 -> 2026-12-19.
- XAUUSD: XAUUSD.ftm2 (FTMO + real swaps) except 2021-01-01 -> 2021-10-01 (FTMO gold faulty) = XAUUSD.d21 (Dukascopy) native runs.
- USDJPY, BTCUSD: .ftm2 (FTMO + real swaps), existing native-swap runs (FTMO vs Exness All EAs 2026-12-26).
- Commission per lot round trip: XAUUSD 6, USDJPY 5, US100 0, BTC = earlier assumed rate (as native_streams.py). Weekend / holiday flat applied (profile rule).

## Split (data_split rule, end 2026-12-19 exclusive)
development 2020-01-01 -> 2023-12-19; validation 2023-12-19 -> 2024-12-19; OOS 2024-12-19 -> 2026-12-19 (viewed in earlier studies: retrospective, not untouched).

## Method (generic trade-level replay, entries fixed at the native fills)
Every native trade keeps its entry time / side / fill. Exits are replayed bar by bar on the same feed's M1 bid bars (+ bar spread for shorts' exits).
- Pass A (structure / timing, original exits = native result): direction (both / long / short), one weekday removed (each of Mon..Fri) or none,
  entry-time window (all / first half / second half of the EA's own entry times, split at the median dev entry minute-of-day). No other data-picked filters.
- Pass B (exits, on the pass-A pick): initial stop = original / % of price (0.25, 0.5, 0.75, 1, 1.5, 2) / daily ATR14 x (0.25, 0.5, 1, 1.5);
  target none / 0.5 / 0.75 / 1 / 1.5 / 2 / 3 / 4 / 6 R; break-even off / +0.5R / +1R; trail none / R-trail 1R / R-trail 1.5R / daily-ATR 0.5 / 1 /
  chandelier (extreme since entry - 3 x H1 ATR14) / M15 EMA20 / M15 EMA50, trail start entry / +0.5R / +1R; exit time = original (no later than the native close) or
  hold (only weekend / holiday flat).
- R of a variant = P&L / its own initial stop distance (risk is always 0.5% of balance to the stop). Costs: native entry cost + commission; swap pro rata to hold time.
- Score (dev only): mean rank of PF and R/DD among configs with >= 50% of the raw trade count and PF >= 1.10. Plateau: >= 70% of the one-step neighbours
  profitable in dev with median PF >= 1.05. Top 3 plateau finalists -> validation; pick = best validation R/DD that BEATS raw validation R/DD and is > 0.
  Else NO_IMPROVEMENT -> keep raw. OOS once on the pick (diagnostic). Stage 6 on the pick: walk-forward (robustness.walk_forward, top-500 dev family, p <= 0.10),
  MC resample / randomize, 2x cost.
- Parity gate per EA: replay with original stop + original target + exit at the native close time must match native R within 5% total and >= 95% of trades within
  0.05R; an EA failing parity is reported, not optimised.

## Recommendation rule
APPLY only if: validation beats raw, walk-forward PASS, MC pass, 2x cost > 0, and the EA has inputs for the change (else "needs code change + native confirmation").
Otherwise KEEP. Native MT5 confirmation of every APPLY before any build.

## Addendum A (2026-12-30, before any optimisation result; native raw runs started, not yet read)
Owner: "what already optimized no need to recheck please". Roster reduced to the 6 Steady EAs that never had an optimisation:
Nasdaq Efficiency Breakout, USDJPY Gotobi, Gold Donchian Scalper, XAU RSI VWAP, US100 Selective ORB V3, ORB VP Volume Confirmed (XAUUSD).
Kept as they are, NOT re-run: Nasdaq 5M, USDJPY London, Overnight Bias ORB, Gold Breakout QL, Morning Momentum, Gold Range Breakout, NQ Box B2, BTC Gold Breakout
(earlier optimisations; their native runs in native/ are raw baselines only).
Exit-time rules used by the replay ("original" exit time):
- NEB, Selective V3: flat 15:55 New York. ORB VP VC (XAUUSD): flat 15:55 New York. Gotobi: close 01:30 UTC.
- XAU RSI VWAP (signal / VWAP exit) and Donchian (no time exit): the native close time is the cap when the native trade did NOT end at its stop / target;
  otherwise no time cap (held until its stop / target / the weekend-holiday flat). Disclosed limitation: the replay does not recompute their signal exits.
- "hold" = no time exit, only the weekend / holiday flat (profile rule, always applied).
One position at a time per EA when the native ledger never overlaps (a later native entry is skipped while the replayed trade is still open); entries the EA
would have taken after an EARLIER replayed exit are not created (disclosed). Parity gate (replaces the one above): on native trades that closed at their
ORIGINAL stop, target or time exit (not trailed / break-even moved), the replay with the original exits must match >= 95% within 0.05R and total R within 5%.

## Addendum B (2026-12-30, before any result for these EAs): Best Plus 16
Owner: "do same for the best 16 profile EAs". Best Plus 16 (Packages/BestPlus16, 15 charts) = Steady EAs + EMA3, Gold NightFollow B, USDJPY Breakout NYC / Daily.
Already optimised (not re-run): Nasdaq 5M, USDJPY London, ONB, Gold Breakout QL, Morning Momentum, NQ Box B2, BTC Gold Breakout, Gold NightFollow (2026-12-28 stages B / C);
NEB, Gotobi, Donchian, ORB VP VC done in this study today. Never optimised -> run now with the identical method: EMA3 (XAUUSD H4), USDJPY Breakout NYC (G7 slot), USDJPY Breakout Daily (G8 slot),
package EX5 + inputs of Packages/BestPlus16, FTMO prices (USDJPY.ftm2; gold .ftm2 + 2021 Dukascopy). Time exits: EMA3 = native close cap when not stop / target (signal / news exits);
NYC = 11:00 New York after the entry; Daily = 21:00 Bucharest (EU DST) after the entry.

## Addendum C (2026-12-30) - USDJPY spread repair
FTMO's USDJPY export has a flat 5-pip spread Jan-Sep 2021 (FTMO vs Exness All EAs 2026-12-26/USDJPY2021_CHECK.json). Re-run of the SAME procedure (unchanged grid, split,
score, plateau, pick, gates) for usdjpy-gotobi, usdjpy-breakout-nyc, usdjpy-breakout-daily on native runs of USDJPY.ftm5 (repaired spread, FTMO swaps;
native-spfix/<key>-ftm5) and replay bars CalyxFTMO2/USDJPY_m1.spfix.bin. Outputs in spfix/ (PREP / PARITY / search / GATES / OPTIMIZATION_SPFIX.png). Earlier results kept.
