# Trend-directed doubling grid, $3k account — RAW (frozen 2026-12-04, before any result)

Owner request 2026-12-04: use our grid EAs for buys AND sells on Nasdaq (USTEC), BTCUSD and XAUUSD; the overall trend decides
buy or sell; simulate on a $3k account as before (`XAU Doubling Grid Raw 2026-09-13`, all four $3k gold starts were stopped out).

## Base = the 2026-09-13 doubling grid, unchanged except where stated
- Basket: first leg at market; each further leg doubles the lot (x2) every STEP against the first entry; no rung cap.
- Exit: one leg -> close at first entry + STEP (in the trade direction); two or more legs -> close the WHOLE basket when price returns
  to the first entry (gross price breakeven of leg 1, not net of costs).
- Daily target: no new basket once today's closed net cash >= $300 (broker midnight). Open baskets carry over nights / weekends.
- No stop loss, no equity stop (RAW). Broker min / max lot, margin and stop-out enforced by the tester; a rejected rung is retried
  no faster than once a minute, never replaced by a smaller lot. First native stop-out deal ends the run (TesterStop).

## Changes to make it multi-asset and two-sided (declared assumptions)
1. TREND (new): at each basket start, read the last two COMPLETED D1 bars' EMA50 and EMA200 (close). EMA50 > EMA200 -> BUY basket,
   else SELL basket. Direction is fixed for the life of the basket (the trend is not re-checked mid-basket).
2. STEP = 0.5% of the first entry price (the old $10 at gold ~$2,000 = 0.5%). Same in % on all three assets.
3. Start lot sized by notional: $4,000 (old 0.02 lot x $2,000 x 100 oz), rounded to the lot step, at least the broker minimum
   (USTEC min 0.05 lot ~ $1.25k; BTC 0.01 ~ $0.9k; gold 0.01 ~ $4k: gold therefore starts at 0.01 = ~1x the old notional).
   Rung k = start x 2^k rounded to step.
4. Sell basket mirror: adds at bid >= first + STEP x legs; exits at ask <= first - STEP (1 leg) or ask <= first (2+ legs).

## Variants (all fixed now)
- TREND   : as above (main).
- LONG    : always buy (= the old design, % step) — control: does the trend filter help?
- RANDDIR : random buy / sell per basket (seed 1) — control: is the trend better than a coin?
- CAP5    : TREND + max 5 legs (1+2+4+8+16 = 31 units) + basket cash stop: close the basket when its floating net loss
            >= 20% of the balance at basket start ($600 at $3k). Client-side close, not a guaranteed max loss.

## Account / tester
$3,000 USD, Exness-MT5Trial16 (isolated tester only), hedging, 1:2000 (tester; real Exness tiers for indices / crypto are lower),
native Model 1 (1-minute OHLC) for all windows, 150 ms delay; Model 4 confirmation of TREND 1y on each asset.
Windows (independent $3k starts, end 2026-11-28 exclusive): 6m 2026-05-28, 1y 2025-11-28, 3y 2023-11-28, 5y 2021-11-28,
all 2019-07-16. A window label is a horizon, NOT survival.

## Report
Per asset x variant x window: end balance, net, trades, trades/month, trades/day, baskets, max legs, max lots, floating equity DD,
stop-out date (if any), days survived, first time balance >= $6,000 (closed, flat). Buy & hold comparison on the same windows.
Disclosures: grids / martingale escalation are banned by several prop firms (Leveraged / Turbo); real ticks only from 2026-01.
One start per window cannot estimate a survival probability.
