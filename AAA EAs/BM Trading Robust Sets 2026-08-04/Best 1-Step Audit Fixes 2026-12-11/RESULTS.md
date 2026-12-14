# Best 1-Step: CoTrader audit fixes, old vs new (2026-12-11 -> 2026-12-14)

In-sample research. Backtest / replay results, not a forecast. Same engines, seeds and rules as `Best 1-Step Final 13 2026-12-08`;
only the trade streams changed (Asia Breakout removed after C2; Nasdaq 5M at its true 1.0 R scale, C3).

## Streams (2021-10-07 -> 2026-10-06, 60 months, ~1,260 weekdays)
| Stream | EAs | Trades | /month | /day (weekday) | R | PF |
|---|---|---|---|---|---|---|
| Old report stream (Nasdaq x4/3) | 13 | 5,102 | 85.0 | 4.05 | +817.0 | 1.361 |
| Same 13, corrected | 13 | 5,102 | 85.0 | 4.05 | +792.1 | 1.384 |
| NEW challenge A12 (no Asia, no RS) | 12 | 4,913 | 81.9 | 3.90 | +758.4 | 1.387 |
| NEW funded A13 (no Asia, + RS) | 13 | 5,633 | 93.9 | 4.47 | +819.6 | 1.373 |

Stop-out check (median close-at-SL, net): every EA -1.001 to -1.013R; Gotobi -1.061R (gross -1.000R, extra = FTMO commission on a 12-pip stop).
Gold Breakout QL in the stream = the tested long-only v1.20 ledger; the installed Together v1.30 (both sides) is NOT in these sims.

## Guarded, FTMO 1-Step challenge, $100k, 0.5% (MC 2,000 paths; history = every weekday start)
| | Pass <=30 d | <=60 d | <=90 d | <=180 d | Lost | Median days | Median trades |
|---|---|---|---|---|---|---|---|
| OLD 13 (Asia in) MC | 21.3% | 55.5% | 76.8% | 92.4% | 6.5% | 52 | 119 |
| NEW 12 MC | 19.9% | 53.2% | 75.6% | 92.6% | 6.1% | 53 | 124 |
| OLD 13 history | 21.1% | 62.2% | 79.7% | 91.8% | 8.1% | 47 | 109 |
| NEW 12 history | 20.7% | 59.6% | 77.5% | 93.2% | 3.7% | 50 | 114 |
| NEW 12 dev 2021-23 / val / OOS <=180 d | | | | 89.6 / 90.0 / 100% | 3.3 / 10.0 / 0% | 54 / 48 / 46 | |

## Guarded, FTMO 1-Step funded, $100k, 0.5%, reinstall after every reward (MC 36 months)
| | Monthly income while alive (median) | 3-year total median | Lost by 12 m | Lost by 36 m | Median life |
|---|---|---|---|---|---|
| OLD 14 (Asia + RS) | $4,484 | $85.0k | 34.7% | 75.0% | 557 d |
| NEW 13 (+ RS) | $4,393 | $98.0k | 30.4% | 68.1% | 669 d |
| NEW 12 (no RS) | $4,311 | $100.0k | 29.8% | 66.4% | 690 d |
History (1 year): old 14 $4,676/month, 32% lost; new 13 $4,291/month, 34% lost.

## No guard, multi-firm engine, $100k, MC 36 months (monthly median net income)
| Account @ risk | OLD 13 | NEW 12 | OLD +0.05R cost | NEW +0.05R cost |
|---|---|---|---|---|
| FTMO 1-Step 0.25% | $2,716 | $2,515 | $1,756 | $1,591 |
| FTMO 1-Step 0.4% | $4,302 | $4,032 | $2,668 | $2,490 |
| FTMO 1-Step 0.5% | $4,994 (5.2 buys) | $4,802 (3.5 buys) | $3,006 | $2,731 |
| FTMO 2-Step 0.5% | $4,705 | $4,416 | $2,930 | $2,716 |
| FTMO 2-Step 0.75% | $6,654 | $6,278 | $4,174 | $3,857 |

Files: RESULTS.json (compare.py), F1P-/F1F-A12/A13*.json, ../Multi Firm Funded 2026-11-17/TYPES_B1A12/A13*.json.
