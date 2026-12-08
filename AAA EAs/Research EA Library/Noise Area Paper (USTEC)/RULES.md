# Noise Area (paper version) - raw test rules (FROZEN 2026-12-04, before any run)

Source: Zarattini, Aziz, Barbon (2024) "Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)"
(full text read 2026-12-04 from alexandria.unisg.ch; Money Show slides). Owner: "do it" after the comparison with Matteo Conti's
sheet (`Noise Band 15M Raw 2026-12-04/`, rejected). Raw only, no optimisation. Paper: SPY 2007 -> 2024, 7,668 trades (VWAP version),
hit ratio 43%, Sharpe 1.24 (1x) / 1.33 (vol target), net of $0.0035/share + $0.001 slippage.

Tags: [PAPER] stated in the paper, [ASSUME] our choice.

## Clock, data
- New York time from server UTC (US DST). M1 bars. USTEC (main) and US500 (SPY proxy), Exness CFDs. [ASSUME]
- Open = open of the 09:30 M1 bar; Close(HH:MM) = close of the M1 bar ending at HH:MM; prior close = close of the last bar
  starting before 16:00 on the prior trading day. [PAPER: Open_9:30, Close_t-1,16:00]

## Noise area [PAPER]
- move(day, HH:MM) = |Close(HH:MM) / Open - 1|; sigma(HH:MM) = mean over the last 14 days (D20 variant: 20).
  A day is used only if it has the 09:30 bar and every grid bar. [ASSUME]
- Upper = max(Open, prior close) x (1 + sigma); Lower = min(Open, prior close) x (1 - sigma).

## Decisions only at HH:00 and HH:30, 10:00 -> 15:30 NY [PAPER], price = close of the M1 bar ending at the check time
- VWAP = session VWAP from 09:30 (typical price x tick volume, M1). [PAPER: VWAP from market-hours data; ASSUME tick volume]
- Long trailing stop = max(Upper, VWAP); short = min(Lower, VWAP). [PAPER]
- Holding long: price < Lower -> close and go short (reversal) [PAPER]; else price < max(Upper, VWAP) -> close. Mirror for shorts.
- Flat: price > max(Upper, VWAP) -> long; price < min(Lower, VWAP) -> short. [PAPER: price above the area; ASSUME the VWAP
  side too, because an entry on the wrong side of VWAP would breach the paper's trailing stop at the same check]
- Re-entries at later checks are allowed (the paper's trade count rises with the VWAP stop). [PAPER]
- No fixed stop or target. [PAPER] Everything flat at 15:55 NY (CFD quotes end at 16:00; paper 16:00). [ASSUME]
- Market orders at the first tick after the check time.

## Sizing
- PAPER (main): notional = 1.0 x balance at the start of the day, lots rounded DOWN. [PAPER: 100% of AUM]
- DYN: notional = min(4, 2% / sigma_daily) x balance, sigma_daily = stdev of the last 14 daily 16:00-close returns. [PAPER]
- R in tables = net profit / 1% of the balance at entry (book-keeping only; there is no stop).

## Versions
USTEC: PAPER, DYN, EMA20 (Conti's trail: EMA20 of M15 closes instead of VWAP, in entry and trail), D20 (20-day sigma),
RAND1 / RAND2 (the real rule runs as a shadow position; each real position takes a random side, flips / exits when the shadow does).
US500: PAPER, DYN, RAND1.
Pipeline: random-entry control (200 copies, same times and holding, no stop), three-way MC, 2x costs, best-day check, buy & hold (cached).
Windows: 2019-07-16 -> 2026-11-28, data_split dev / validation / OOS, standard 6m / 1y / 3y / 5y. Native Model 4, $10k, 150 ms.

## Raw gate (house standard, MAIN = USTEC PAPER)
PF >= 1.15; dev and validation > 0; without best 5 days > 0; >= 1 trade/month; beats random-direction controls; MC resample red <= 5%,
randomize red <= 10%; total > 0 at 2x costs; random-entry p <= 0.10.
