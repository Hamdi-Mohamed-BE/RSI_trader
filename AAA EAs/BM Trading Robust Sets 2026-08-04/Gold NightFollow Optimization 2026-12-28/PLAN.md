# Gold NightFollow - optimisation (frozen 2026-12-28 before any search run)
Owner 2026-12-28: "optimize the gold nightfollow one too through pipeline". Raw (`Gold NightFollow Raw 2026-12-28/`): 08:00 NY vs previous 16:00 NY -> follow, 1% stop, out 16:00 NY:
1,745 trades +80.8R PF 1.17 DD 12.8R (2020 -> 2026-12-24).
Data = the raw test's: FTMO XAUUSD M1 (CalyxFTMO2/XAUUSD_m1.bin) with 2021 replaced by Dukascopy (CalyxOOS/XAUUSD_duka2021_m1.bin). FTMO commission $6 / lot RT.
Engine: per New York day a minute matrix (00:00-17:00 NY) of M1 bid open / high / low + spread; entries / exits at the bar open of the chosen minute (buy at ask, sell at bid, exits the
opposite side); stops on bid lows (longs) / ask highs = high + spread (shorts); a bar touching stop and target = stop (conservative); gaps fill at the bar open.
R = price result / stop distance - commission. Parity gate: RAW within 2% trades and 5% R of the native run, else stop and fix.
Split (data_split, end 2026-12-29): dev 2020-01-01 -> 2023-12-29, validation -> 2024-12-29, OOS -> 2026-12-29.

## Search space (82,944 settings)
- REF reference time (NY, previous trading day): 14:00 / 16:00 (raw) / 16:55
- ENT entry time (NY): 02:00 / 05:00 / 08:00 (raw) / 09:30
- EXIT time (NY): 12:00 / 14:00 / 16:00 (raw) / 16:55
- MODE follow (raw) / fade the overnight move
- SIDE both (raw) / long only / short only
- MOVE minimum overnight move |entry price / ref - 1|: 0 (raw) / 0.2% / 0.5%
- SL: 0.5% / 1% (raw) / 1.5% of price / 1 x ATR (ATR = mean New York day high-low of the 14 previous days)
- TP: none (raw) / 1R / 2R
- TRAIL: none (raw) / 1R behind the best price since entry (dynamic trailing)
- BE: no (raw) / stop to entry at +1R
- DAYS: Mon-Fri (raw) / no Monday

## Selection (dev only) and gates (same as the GBPJPY / Nasdaq studies of today)
1 eligible dev trades >= 200; rank dev R / closed DD. 2 plateau: >= 70% of one-step neighbours dev R > 0; first 3 = finalists. 3 validation R > 0 and R/DD >= raw; best val R/DD = PICK,
none -> NO_IMPROVEMENT (keep raw). 4 walk-forward 3 y / 1 y pre-OOS, p <= 0.10. 5 OOS once; on the PICK three-way Monte Carlo, 2x cost, random-entry control and a native MT5 confirmation.

## Addendum 1 (2026-12-28, after the first decision) - trailing-stop search
Owner: "yes try EMA and ATR trailing stops too, try all possible options here". Stage A result (PICK, walk-forward FAIL) and the 2025-26 OOS were already viewed -> anything found here is
EXPLORATION, labelled so; the stage A decision stands unless a stage B pick passes every gate (validation, walk-forward, Monte Carlo, native confirmation).
Stage B space = 21 structures x 24 stop/target settings x 46 trailing settings = 23,184:
- structures (REF, ENT, EXIT, MODE, SIDE, MOVE, DAYS): the raw one + the 20 best by dev R/DD of stage A (dev trades >= 200; dev data only)
- SL 0.5 / 1 / 1.5% / 1 ATR; TP none / 1R / 2R; BE no / yes
- trailing type: none; R-based 0.5 / 1 / 1.5 stop distances behind the best price; daily-ATR 0.25 / 0.5 / 1 x ATR(14 NY days) behind the best price; M15 ATR(14) 1 / 2 / 3 x behind the
  best price (chandelier); EMA trail = stop at the EMA of M5 20 / M5 50 / M15 20 / M15 50 / H1 20 closes when it is on the profit side of the bar open (values of the last closed bar)
- trailing activation: from entry / after +0.5R / after +1R best excursion
Neighbours: one step in SL / TP / BE / activation, one step inside a trailing family, one step to a structure neighbour present in the set. Same selection rules (dev trades >= 200,
R/DD rank, plateau >= 70%, validation vs raw, walk-forward p <= 0.10), then OOS / Monte Carlo / native for a PICK. Engine parity re-checked (TT none / R1 = stage A).

## Addendum 2 (2026-12-28) - stage C = the new pipeline exit grid (PIPELINE.md 5.2a, amended today)
Owner: re-run gold with the full new grid. Same 21 structures as stage B. SL % of price 0.25 / 0.5 / 1 / 1.5 / 2 and daily ATR 0.5 / 1 / 1.5 / 2 / 3; TP none / 0.5 / 0.75 / 1 / 1.5 / 2 / 3 / 4 / 6R;
break-even none / +0.5R / +1R; trailing none, R 0.5 / 1 / 1.5, daily ATR 0.25 / 0.5 / 1, M15-ATR chandelier 1 / 2 / 3, EMA M5 20 / 50 / 120, M15 20 / 50, H1 20 / 50; start entry / +0.5R / +1R.
21 x 10 x 9 x 3 x 49 = 277,830 settings. Selection, gates and the stage-A raw reference unchanged; the 2025-26 OOS was already viewed (exploration label stays).
