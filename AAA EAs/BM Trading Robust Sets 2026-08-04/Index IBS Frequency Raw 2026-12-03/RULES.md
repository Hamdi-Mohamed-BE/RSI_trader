# Index close-location (IBS) at 2-4 trades a week: raw screen (frozen 2026-12-03, before any result)

Owner 2026-12-03: "can we make it day trading or swing trading strategy on avg 2-4 trades a week?" Base: the Riptide IBS idea (`Nasdaq IBS Riptide Raw
2026-12-03/`, ~0.6 trades/week; optimised version `Nasdaq IBS Optimization 2026-12-03/` ~0.25/week, not qualified). Raw rules only: no fitting here.
The optimised pick's settings are NOT reused (that would leak its search into this screen); thresholds are the raw MAIN 0.2 / 0.8.

## Common
- Exness USTEC / US500 / US30 CFDs, M1 bid bars + bar spread (bars/, read-only export; specs.json). NY clock, US DST. 1x notional of equity per position.
- Costs: spread in prices; swap from specs.json (points per lot per calendar night: long USTEC -6.204, US500 -1.578, US30 -10.52; short 0);
  commission per lot round trip USTEC $0.625 (native ledgers), US500 $0.25 and US30 $1.30 ASSUMED until a native run shows them.
- Score = (price - range low) / (range high - range low); range = RTH bars 09:30 NY -> now (+ the price). Price = open of the M1 bar at the check minute.
- R = net trade return in % of balance (1x notional). Windows: all 2019-07-16 -> 2026-11-28 (US500 data end 2026-11-24); dev / val / OOS = data_split.

## Designs
SWING (one check a day at 15:55 NY, positions held overnight, no stop):
- S_L: long only, buy <= 0.20, sell >= 0.80 (= raw MAIN), per index.
- S_LS: long AND short: flat & <= 0.20 -> buy; flat & >= 0.80 -> sell short; long exits >= 0.80, short exits <= 0.20; on an exit day the opposite entry
  is taken at the same check if its condition holds (reversal).
DAY (flat by 15:55 NY, no overnight, no swap, no stop):
- D_FADE: checks every 30 min 10:30 -> 15:00 NY; flat & score <= 0.10 -> buy, >= 0.90 -> sell short; exit at a later check when the score crosses 0.50
  (long >= 0.50 / short <= 0.50) or at 15:55; one position at a time, at most 2 entries a day.
- D_FOLLOW (declared mirror, the trend reading of the same extreme): same checks, buy >= 0.90, sell <= 0.10, exit at 0.50 cross or 15:55.
Each design per index (USTEC, US500, US30) and as a 3-index basket (each index 1/3 notional; basket R = sum / 3; trades counted across indices).

## Frequency target and gate
- Target: 2-4 trades a week on average = 8.7-17.4 a month (all period). Single index or basket.
- Raw gate (unchanged): all-period PF >= 1.15, dev and val > 0, without 5 best days > 0, beats a random control, MC resample <= 5% / randomize <= 10%,
  2x costs > 0, compared with buy & hold.
- Screen = numba engine (parity: S_L on USTEC must equal the raw native MAIN ledger, same rule as the optimisation parity gate). Any design that passes
  the frequency target and the gate in the engine is then confirmed natively (Model 4) before it is reported as passing; shorts / day mode get native parity.
- Random control for survivors: 200 engine copies with random direction at the same entry times and the same exits.

## Addendum 1 (2026-12-03, owner: "what about using some kind of trailing stop? and re-enter again"), declared before any trailing result
Long only (shorts and day versions failed above). Six declared versions = trail k x entry checks, on USTEC, US500, US30 and the 3-index basket:
- Trailing stop: k x D1 ATR14 (SMA of RTH true range, previous 14 days, fixed at entry) below the highest bid high since entry; checked on every M1 bar
  (stop checked before the high updates; fill at the stop or the bar open if gapped). k = 0.5, 1.0, 1.5. The IBS exit (>= 0.80 at a check) is kept.
- Entry checks: E1 = 15:55 NY only (as raw); EA = every 30 min 10:30 -> 15:00 and 15:55 NY. Long when flat and score <= 0.20.
- Re-entry: after any exit a new entry is allowed at the next check where the condition holds (same day included), at most 2 entries per index per day.
- Positions may be held overnight (swap as above). Gate, target and native confirmation rules unchanged; 6 versions tested = multiple-testing disclosed.
