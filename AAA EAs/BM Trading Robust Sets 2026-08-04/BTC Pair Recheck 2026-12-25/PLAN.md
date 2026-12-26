# BTC pair recheck (frozen 2026-12-25 before any run)
Question: does adding BOTH raw BTC lanes (Gold Breakout QL BTC + Noise Band BTC) to the current 12-EA Best 1-Step profile still beat the current profile once the guard
is modelled fully, and does the gain survive timing / cost changes? FTMO 1-Step $100k, 0.5%, every weekday start 2020-01-01 -> 2025-12-15, funded payout every 30 days,
reinstall after payout (as earlier), 3-year totals. Engine = Guard Fit Instead Of Block 2026-12-24/full3y.py NEW_US2 (guard as installed: shrink-to-fit, best day 4.9%, USTEC 2%,
2.5% total / 3x symbol / 2.5% daily reserve / 7 entries / 3 losses / 2.5% latch).

## Corrections to the guard model (apply to EVERY stream, CUR included)
C1 Pending orders count: while a Gold Breakout QL chart is armed (01:00-20:45 UTC, no open position of that EA on that symbol, < 3 entries that UTC day; XAU Mon-Fri, BTC every day)
   its buy + sell stop pair reserves 0.5% of balance (OCO pair counted once, FTMOOcoPairMagic) in the 2.5% total cap, the symbol cap and the daily reserve of OTHER entries.
   Assumes the BTC Gold Breakout chart is built with the same OCO-pair rule (else it would reserve 1.0%).
C2 Gold Breakout fills skip guard checks (FTMOStopOrdersNoChecks): admitted at 0.5% sizing (lots rounded down, else broker minimum lot), even after the target is met; they still count
   as open risk / entries for everything else.
Not modelled (same for all streams): news guard, slippage beyond the recorded fills, FTMO price feed (Exness data).

## Variants
A  corrected guard: CUR, CUR_GB, CUR_NB, CUR_GBNB (all starts)
B  funded handover 7 days instead of 3: CUR, CUR_GBNB
C  BTC trades shifted in time (breaks the exact BTC-vs-rest alignment, keeps BTC's own path): CUR_GBNB with BTC +7 d, -7 d, +14 d
D  BTC cost stress: extra 0.065% of notional per BTC round trip (FTMO-like crypto commission, ASSUMED): CUR_GBNB
Rule (fixed): add the pair only if in A it is <= 1 point worse on pass <= 180 d and on challenges lost AND the funded 3-year median beats CUR by > 5%, AND the 3-year median
still beats CUR (same variant) in B, in every C shift and in D.
