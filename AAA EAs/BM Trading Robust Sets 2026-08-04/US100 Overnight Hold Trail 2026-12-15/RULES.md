# US100 overnight / weekend holding + trailing stops (research, 2026-12-15)

Owner: "for all the us100 bots that auto close before day end try overnight and over weekend holding; try different trailing stops etc if those make
them better; just try for now". Frozen before any variant was run.

## EAs (Best 1-Step, US100 = Exness USTEC, all flatten intraday)
| EA | Production exit |
|---|---|
| Overnight Bias ORB (ONB) | stop 0.30 x ADR15 (true range), target 0.90 x ADR (3R), flat 15:30 NY |
| Morning Momentum (MOM) | stop 75 pts, no target, flat 14:50 CT = 15:50 NY |
| Nasdaq Efficiency Breakout (NEB) | stop 2 ATR, no target, no trail, flat 15:55 NY |
| Relative Strength (RS) | stop 0.6 x 20-day range, target 1.0 x range, flat 15:58 NY |
| US100 Selective ORB V3 (SEL) | target 0.5R, (BE at 1R never reached), flat 15:55 NY |
Nasdaq 5M already holds overnight (not in scope).

## Method (Python replay, NOT native MT5)
- Entries = the since-2019 native MT5 runs of the installed package (`Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13.json`: entry time, side,
  fill, initial SL / TP, commission per unit). Entries are kept; only the exit is replayed.
- Exits on Exness USTEC M1 bid bars (2019-07-16 -> 2026-12-14, read-only export). Long exits at bid, short exits at ask = bid + bar spread
  (bar spread 0 in most 2025-26 bars -> 1.3 pts, the 2025 median; ASSUMPTION). Scan starts the minute after the entry.
  SL first if SL and TP are both inside one bar; a gap through a level fills at the bar open (worse).
- Swap: Exness current spec (same as the MT5 tester): long -620.4 points/lot/night = 6.204 index pts per night, short 0; charged per 00:00 UTC
  crossing on Mon-Fri nights, Friday night x3. Commission = the native per-trade value.
- R = (exit - entry) x side + commission - swap, divided by the entry's initial stop distance (1R, as in the report).
- Production replay must reproduce the native R (parity): >= 90% of trades within 0.05R and total R within 5%, else the engine is fixed first.

## Variants (per EA)
- HOLD: DAY (production flat time) / ON (no daily flat; closed at the EA's flat time on Friday) / WE (held through weekends).
- MANAGEMENT: AS (production stop/target) / BE1 (stop to entry at +1R) / TR1, TR15, TR2, TR3 (trailing stop 1 / 1.5 / 2 / 3 R behind the
  best price, starting at +1R) / for EAs with a target also NOTP (target removed) and NOTP + each trail.
- CARRY (ON / WE only): SKIP (a new entry of the same EA is skipped while one is open; matches the EAs' one-position rule) / REPLACE (close the open
  one at the new entry and take it).
- Safety cap for ON / WE: closed after 10 calendar days if still open (reported).

## Decision rule (frozen)
A variant is BETTER than production for an EA only if: total R higher, closed-trade max drawdown (R) not higher by more than 10%, and R not lower in
any of the three periods (dev 2019-07-16 -> 2023-12-15, val -> 2024-12-15, OOS -> 2026-12-15). Ties / mixed = NOT better. Profile-level and FTMO sims
only for BETTER variants, after this screen. In-sample: every variant is fitted on years already seen. FTMO funded forbids weekend holds (WE = research).
Every table shows trades, trades / month and trades / day.
