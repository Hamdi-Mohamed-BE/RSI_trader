# Nasdaq "Riptide" close-location raw test (frozen 2026-12-03, before any run)

Owner 2026-12-03 (pasted social post): "When the Nasdaq closes near the bottom of its day, it buys. Then it sells after a close near the top.
474 trades. 71.3% won. Nasdaq's biggest drop 37.7%, this bot's 15.7%. Up 1,363% against 820 for holding." Owner: "test raw version as it's for now".
The creator's exact rules / thresholds / instrument are not published. This is the standard internal-bar-strength (IBS) reading of the description.

## Rules (MAIN)
- Instrument: Exness USTEC (Nasdaq 100 CFD), the only Nasdaq data we have (2019-07-16 ->). Day = New York regular session 09:30-16:00 NY (DST aware).
- Score at the decision time = (price - session low) / (session high - session low), session high / low from M1 bars 09:30 NY -> now, price = bid.
- Decision once per NY weekday at 15:55 NY (the CFD's quotes end at 16:00 NY on 2020-24 data, so a 16:00 close cannot be traded).
- Flat and score <= 0.20 -> buy at market. Long and score >= 0.80 -> sell at market. Long only, one position, no stop, no target, no time exit.
- Size: 100% of equity notional at entry (lots = equity / (ask x contract)), rounded down. Costs: tester spread, commission, swap (held overnight).
- Early-close days (13:00 NY) have no 15:55 decision: no entry / exit that day (declared limitation).

## Variants (declared now)
- T10: 0.10 / 0.90. T30: 0.30 / 0.70 (threshold sensitivity).
- RAND1 / RAND2: random-entry controls: on flat decision days buy with probability p (= MAIN entries / MAIN flat decision days, set from the MAIN run and recorded),
  same IBS exit, seeds 1 / 2.
- Buy & hold USTEC (pipeline buy_hold.py) on the same windows.

## Windows / evidence
- Native Model 4 (real ticks only from 2026-01; earlier generated), $100k, 150 ms. MAIN: all 2019-07-16 -> 2026-11-28 + the standard 6m / 1y / 3y / 5y windows
  (fresh $100k each, end 2026-11-28). Other variants: all only.
- Split (data_split): dev 2019-07-16 -> 2023-11-28, val -> 2024-11-28, OOS -> 2026-11-28 (raw rule, nothing is fitted).
- "R" in tables = net profit / 1% of the balance before the trade (= % return units). Win = net profit > 0.
- Raw gate: all-period PF >= 1.15, dev and val > 0, without the 5 best days > 0, >= 1 trade / month, beats RAND1 / RAND2, MC resample red <= 5% and randomize red <= 10%,
  total > 0 at 2x costs. Compared to buy & hold (return and equity DD) as required.
