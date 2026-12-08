# Relative Strength (Matteo Conti sheet) - raw test rules (FROZEN 2026-12-05, before any run)

Source: Matteo Conti video "How to scale a $500k Funded with a bulletproof process" (youtube _p0sQu9wsnk, 19:05-19:08), his PDF
"Multicharts Strategy Sheets - Set 2", page 6 "RELSTRENGTH_V3 - NQ against its ES beta - long and short", read frame by frame. Owner: "test it".
Tags: [SHEET] on his page, [ASSUME] our translation.

## Data, clock
- USTEC M1 (NQ proxy) with US500 M1 (ES proxy) as the second series, Exness CFDs, server = UTC, New York time with US DST. [SHEET: @NQ#C + @ES#C 1 min, CT; ASSUME CFDs]
- Regular session (RTH) = 09:30-15:59 New York M1 bars. "Clean" RTH day = weekday with >= 380 USTEC RTH bars and the last RTH bar at 15:50 or later. [ASSUME]
- No trading on NYSE early-close days (Jul 3 when a weekday before Jul 4 holiday, day after Thanksgiving, Dec 24) or holidays (no RTH bars). [SHEET: "NYSE holidays and early closes are skipped"]

## Signal [SHEET]
- Anchor = last close before the 09:30 New York open (close of the bar starting 09:29), for both symbols.
- One check per day on the bar ending 10:00 New York (09:00 CT), i.e. 30 one-minute bars after the open.
- Relative move = ln(NQ_10:00 / NQ_anchor) - beta x ln(ES_10:00 / ES_anchor).
- beta and residual variance from 1-minute RTH log returns over the last 20 clean RTH days (OLS of NQ returns on ES returns, matched
  minutes only; residual sigma = stdev of NQ - beta x ES). [SHEET "averaged over about 20 RTH days"; ASSUME OLS + matched minutes]
- Z = relative move / (residual sigma x sqrt(30)).
- Z >= +1.25: buy; Z <= -1.25: sell short. Market order on the first tick after the check (next bar). One trade a day.

## Exit [SHEET]
- avgRange = mean(RTH high - RTH low) of the last 20 clean RTH days.
- Stop = entry -/+ 0.6 x avgRange; target = entry +/- 1.0 x avgRange (server SL / TP).
- Flat at 15:58 New York (sheet: 15:00 CT = 16:00 NY close; CFD quotes end at 16:00). [ASSUME 15:58]

## Sizing [ASSUME]
- 1% of balance to the stop, lots rounded UP (house standard for raw tests; sheet: fixed contracts). $10k, Model 4, 150 ms.

## Versions
MAIN; LONG / SHORT (one side); Z1.0 / Z1.5; NOBETA (beta fixed 1); OWNMOVE control (Z of the NQ move alone: ln(NQ_10/anchor) / (stdev of
NQ 1m RTH returns x sqrt 30), same threshold / exits); RAND1 / RAND2 (MAIN signal days, random side).
Window 2019-07-16 -> 2026-11-28 (data_split dev / validation / OOS; standard 6m / 1y / 3y / 5y). Ticks before 2026-01-01 are generated.

## Raw gate (house standard, MAIN)
PF >= 1.15; dev and validation > 0; without best 5 days > 0; >= 1 trade/month; beats random-side controls and OWNMOVE; MC resample red <= 5%,
randomize red <= 10%; total > 0 at 2x costs; random-entry control p <= 0.10; buy & hold comparison (cached).
