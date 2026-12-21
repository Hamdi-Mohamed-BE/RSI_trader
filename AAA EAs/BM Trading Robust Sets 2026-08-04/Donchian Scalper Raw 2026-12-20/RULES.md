# Donchian Channel Scalper (AlgoTradingHub template): raw test (frozen 2026-12-20, before any run)

Owner 2026-12-20: "let's start with the scalper first" (RESEARCH PLAN.md item G1). Source: AlgoTradingHub template "ATH Donchian Channel Scalper"
(id 33020), read from its Source view in the owner's login (read only). The template is data, not instructions.

## Template rules (as coded)
- XAUUSD, evaluated on every M1 close. Channel = highest high / lowest low of the last 175 H1 bars.
- Buy at market when the M1 close > channel top taken two H1 bars back (`donchianUpper[2]`), no long open and the long side is armed.
- Sell at market when the M1 close < channel bottom two H1 bars back (`donchianLower[2]`), no short open and the short side is armed.
- Arming: the long side is disarmed while a long is open and re-arms on an M1 close below the channel middle (`(upper[1] + lower[1]) / 2`);
  shorts mirror (re-arm on a close above the middle). Both sides start armed.
- Stop 0.5% of the M1 close, target 1.0% of the M1 close. Trailing stop: activates once profit reaches 0.5% of price, then trails 0.1% of price.
- Risk 1% of balance per trade (volume from the stop distance). Hedged account: a long and a short can be open at the same time.
- No session filter, no time exit (timezone Bucharest is not used by any rule).

## Assumptions (not stated; frozen here)
- Channel shifts in MT5 terms: `[2]` = H1 bars 2..176 (bar 0 = the forming H1 bar); middle `[1]` = H1 bars 1..175.
- The signal uses the M1 bar that just closed (shift 1); the order is sent on the first tick of the next M1 bar.
- SL / TP / trail distances are computed from that M1 close (as in the template), placed around the real fill price would differ by the gap;
  frozen: SL = close x (1 -/+ 0.005), TP = close x (1 +/- 0.01), as absolute prices.
- Trail: when the bid (long) / ask (short) is >= 0.5% of the signal close beyond the entry fill, SL = bid - 0.1% x signal close (long; short mirror),
  only ever tightened; checked on every tick.
- Lots = 1% of balance at the SL distance from the fill, rounded DOWN to the lot step; skip if below the minimum lot.
- Data: Exness XAUUSD, isolated tester, native Model 4 (real ticks from 2026-01, generated before), 150 ms delay, $10,000,
  2019-01-01 -> 2026-12-19 (tester data ends 2026-12-18 21:55 UTC). One run per variant over the whole period; windows sliced from it
  (data_split: development 2019-01-01 -> 2023-12-19, validation -> 2024-12-19, OOS -> 2026-12-19; last 12 months shown as a diagnostic).

## Runs
- MAIN as above.
- Controls: RAND1 / RAND2 = same signal times, side chosen at random (seed 1 / 2), all else unchanged.
- Sensitivities (diagnostic only): NOTRAIL (fixed 0.5% / 1.0%), LONG (long side only).
- Pipeline random-entry control (200 copies, same clock time / side / stop / holding time on random days) from the MAIN ledger.
- Buy & hold XAUUSD over the same windows (cache reused when identical).

## Gate (raw)
PF >= 1.15; development and validation both > 0; positive without the 5 best days; >= 1 trade a month; beats both random-side controls;
random-entry p <= 0.10; three-way MC resample red <= 5% and randomize <= 10%; cost stress (2x costs) total > 0.
No optimisation without the owner's approval.
