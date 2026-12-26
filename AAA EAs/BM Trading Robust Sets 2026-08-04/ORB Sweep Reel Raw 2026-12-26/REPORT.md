# ORB + yesterday sweep reel (Dha86q0OFJG) - raw result 2026-12-26: REJECTED

Native MT5 Model 1, USTEC.exm1 (24 h Exness M1 bars), $10k, 1% risk per trade, 2020-01-01 -> 2026-12-19, commission 0.625/lot/side added. Rules + assumptions: RULES.md.

| Version | Trades | /month | /day | R | PF | Win | Closed DD | dev / val / OOS R | last 12 m R |
|---|---|---|---|---|---|---|---|---|---|
| MAIN (all) | 2,113 | 25.3 | 1.16 | -136.1 | 0.85 | 47.9% | 164.6R | -138.6 / -18.0 / +20.4 | -8.3 |
| BASE (ORB only) | 788 | 9.4 | 0.43 | +15.8 | 1.06 | 54.9% | 16.4R | +5.4 / -7.2 / +17.6 | +2.5 |
| SWEEP only | 1,324 | 15.8 | 0.73 | -153.2 | 0.77 | 43.7% | 160.4R | -144.3 / -10.8 / +1.9 | -11.8 |

Reel window 2021 ->: MAIN 1,777 trades -93.2R win 48.3%; BASE 636 +24.8R PF 1.12 win 55.7%; SWEEP 1,140 -119.2R win 44.2%.
Claim (74% win, +$15.8k, smaller DD) not reproduced: the sweep trades lose every full year except 2025. The base ORB is weakly positive (PF 1.06) and fails validation (-7.2R).
Dropped early (owner rule): no controls / MC / optimisation. 13 trades held past 15:55 New York (holiday half days, market closed); 60 rejected orders = market-closed retries.
