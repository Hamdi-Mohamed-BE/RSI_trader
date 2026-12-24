# Larry Williams Nasdaq breakout - stage 5 optimisation PLAN (frozen 2026-12-23, before any search)
Owner: "mark Larry Williams as yellow and run optimazation on it too". Raw: `YouTube Pair 2026-12-23/` LW (MT5 Model 1, USTEC.dkm1): 1,320 trades +95.8R PF 1.25; val -3.2R.
Data: Dukascopy USTEC M1 bid / ask (NQ Box grid.npz, trading days 2020-01-02 -> 2026-12-18, 07:00-16:59 NY). 1R = 1% of price at 1x notional (as raw). Costs: bid / ask fills,
commission $0.625 per lot (lots = $10k / price). Split (data_split): dev 2020-01-01 -> 2023-12-19, validation -> 2024-12-19, OOS -> 2026-12-19 (OOS viewed once, after the decision).
Engine parity gate: raw LW and LW_REV within 3% of MT5 R and >= 95% same days / sides, else stop.
Search space (one trade a day unless reverse):
- k: 0.25 / 0.35 / 0.5 / 0.65 / 0.8 / 1.0
- range basis: prior RTH range / daily ATR14 (RTH) / mean of last 3 RTH ranges
- anchor: 09:30 open / prior RTH close
- start of triggers: 09:30 / 09:35 / 09:45 / 10:00
- last trigger time: 11:00 / 12:00 / 14:00 / 15:59
- stop: none / the opposite level / 0.25 / 0.5 / 1.0 x range from entry
- target: none / 0.5 / 1.0 / 1.5 / 2.0 x range
- management: none / breakeven after +0.5 x range / trail 0.5 x range after +0.5 x range / trail 1.0 x range after +0.5 x range
- exit: 12:00 / 14:00 / 15:59
- direction: both / long / short
- reverse on the opposite level: off / on
- filter: none / daily trend agrees / vol high / vol low / skip Monday / skip Friday / 15m SMA50-200 agrees / H1 EMA50-200 agrees / narrow prior range (< 20-day median) / wide prior range
Stage 1: one-dimension sweeps from raw. Stage 2: full factorial of the top 2 values per dimension. Score on dev: mean of PF rank and R/DD rank among configs with >= 5 trades / month and
PF >= 1.10. Top 3 -> plateau (>= 70% of one-step neighbours profitable, neighbour median PF >= 1.05). Validation pick: val R > 0, PF >= 1.10 and val R/DD above raw's (raw val is
negative); else NO_IMPROVEMENT. Then (pick only) OOS once, walk-forward (3 y train / 1 y test, pre-OOS, 2,000 blind runs, p <= 0.10), MC, 2x cost, native MT5 confirmation.

## Addendum 1 (2026-12-23, after the parity check, BEFORE any search)
Parity: LW engine 1,319 trades +98.7R vs MT5 1,320 / +96.4R (2.4%, 1,318 same days, median day diff 0.004R) = PASS. LW_REV engine +110.9R vs MT5 +92.7R (20% too good: the engine reverses
exactly at the level, MT5 closes the old position a tick later; 1,318 same days) = FAIL -> the "reverse" dimension is REMOVED from the search (fixed off). Everything else unchanged.

## Addendum 2 (2026-12-23, after the native confirmation of the first pick)
Native MT5 of the first pick / finalist 1 (anchor = prior close): +24.3R / -10.3R vs engine +137.8R / +206.9R (same trades: 771 / 1,130). Cause: ENGINE BUG - in the second leg of
the OHLC path a level already passed at the bar open filled at the level instead of the open (free profit whenever the market was already beyond the level, i.e. almost always with the
prior-close anchor at 10:00). First search, stage 6 and native runs moved to INVALID-fillbug/. Fix: a passed level fills at the bar open in every leg (entries, stops, targets).
Same plan, same rule; parity re-checked, search re-run, validation pick decided again. The OOS of the invalid run was seen (disclosed); it is not used for the decision.
