# FX home-hours weakness (Breedon & Ranaldo 2013; Ranaldo 2009): raw test (frozen 2026-12-21, before any run)

Owner 2026-12-21: forex ideas one by one (#3). Sources: Breedon, F. & Ranaldo, A. (2013), "Intraday patterns in FX returns and order flow", Journal of Money,
Credit and Banking 45(5); Ranaldo, A. (2009), "Segmentation and time-of-day patterns in foreign exchange markets", Journal of Banking & Finance 33(12).
Claim: a currency tends to depreciate during its own country's working hours and appreciate during the other country's hours. Rules below are ours.

## Rules (MAIN, London clock, every weekday)
- EURUSD, GBPUSD: sell the pair (buy USD) 07:00 -> 12:00 London (European morning); buy the pair (sell USD) 13:00 -> 20:00 London (US hours).
- USDJPY: buy the pair (buy USD, JPY home hours) 01:00 -> 06:00 London (inside Tokyo 09:00-15:00 JST all year); sell the pair 13:00 -> 20:00 London.
- AUDUSD: sell the pair (buy USD, AUD home hours) 01:00 -> 06:00 London (Sydney / Tokyo overlap); buy the pair 13:00 -> 20:00 London.
- Entry at market at the first tick in the window (within 30 minutes), exit at the window end. Stop 3 x ATR(14) H1, no target, 1% risk, lots rounded UP.
- EA: `EA/FX Home Hours Research EA.mq5` = the FX Fix Flow research EA v1.00 unchanged (PRE = buy-USD window, POST = sell-USD window, set by inputs).

## Assumptions / method
Same as `FX Fix Flow Raw 2026-12-21/RULES.md` (Exness tester, UTC server, UK DST, Model 1 screen, 150 ms, 2020-01-01 -> 2026-12-19, $10k per pair,
R = net / 1% of balance). Owner rule: MAIN first; drop if bad from the start. Gate as the fix-flow study.

## Outcome (2026-12-21) - DROPPED (MAIN bad from the start)
Native Model 1 MAIN, 2020-01-01 -> 2026-12-19, $10k, 1%, ~3,616 trades per pair (43/month): EURUSD -44.4% PF 0.96, GBPUSD -50.7% PF 0.95, USDJPY -55.6% PF 0.92,
AUDUSD see report.log. Controls not run.
