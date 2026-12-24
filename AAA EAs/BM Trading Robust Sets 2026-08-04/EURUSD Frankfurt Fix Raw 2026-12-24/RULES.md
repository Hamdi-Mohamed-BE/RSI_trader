# EURUSD Frankfurt fix (tradebydata_en reel DhV68h3heVw): raw rules, frozen 2026-12-24 before any run
Spoken rule (saveto.ai transcript): every Tuesday to Friday sell EURUSD at 09:00 London time, 40-pip stop loss, no take profit, close at 13:00 London if not stopped.
Reel claim (not evidence): 2015 -> Nov 2026 +$52k at 1 lot, 11 of 12 years profitable; since 2020 +$26k.

- Data: Exness EURUSD M1 bars as the 24 h custom symbol EURUSD.exm1 (same as the FX time-of-day reel study). Native MT5 Model 1, $100k, 1 lot, 150 ms delay,
  2020-01-01 -> 2026-12-19, spread from the bars, no commission (Exness standard), swap from the spec. London clock with UK DST.
- Entry at the first tick at / after 09:00 London (no entry if 5+ minutes late); stop 40 pips from the fill; exit at the first tick at / after 13:00 London.
- R = net USD / $400 (1 lot x 40 pips = 1R).
- Controls only if MAIN looks good: Monday (the excluded day), no stop, random side per day (seeds 1, 2); then random-entry p, MC, 2x spread.
