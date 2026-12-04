# Index IBS at 2-4 trades a week: raw screen — no design meets both the frequency target and the raw gate

RULES.md frozen first. Numba engine on Exness M1 bars, parity vs the native raw MAIN ledger exact (233 / 233 days, 85.6 vs 85.7 R). Engine screen only:
nothing here has native confirmation yet (shorts / day mode / US500 + US30 commissions unconfirmed). SCREEN.json. R = % of balance per trade, 1x notional.

| Design | Trades | /month | /week | /day | Total R | PF | Win | Closed DD R | dev / val / OOS R | MC resample / randomize | Target | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Swing long, USTEC (= raw MAIN) | 233 | 2.63 | 0.61 | 0.12 | +85.6 | 1.57 | 66.5% | 22.7 | +75 / -4.0 / +14.6 | 1.1 / 0 | no | val fails |
| Swing long, US500 | 221 | 2.50 | 0.57 | 0.12 | +48.5 | 1.45 | 63.3% | 20.8 | +37 / +5.2 / +5.9 | 1.8 / 0 | no | pass so far |
| Swing long, US30 | 222 | 2.51 | 0.58 | 0.12 | +60.9 | 1.58 | 68.0% | 9.6 | +38 / +9.9 / +12.7 | 0.5 / 0 | no | pass so far |
| **Swing long, 3-index basket** | 676 | 7.64 | **1.76** | 0.35 | +65.0 | 1.54 | 66.0% | 15.8 | +50 / +3.7 / +11.1 | 0 / 0 | close (below 2) | pass so far |
| Swing long + short, basket | 1,350 | 15.3 | 3.51 | 0.70 | +64.2 | 1.19 | 59.9% | 30.4 | +71 / -17.2 / +10.0 | 0.6 / 64 | yes | FAIL |
| Day fade (10:30-15:00 checks), basket | 5,477 | 61.9 | 14.2 | 2.85 | -62.7 | 0.84 | 52.2% | 63.4 | all negative | 100 / 100 | above | FAIL |
| Day follow, basket | 7,883 | 89.1 | 20.5 | 4.10 | -66.0 | 0.74 | 45.5% | 67.1 | all negative | 100 / 100 | above | FAIL |

Basket R = sum of the three legs at 1/3 notional each. The long basket's 676 trades fall on only 365 distinct days (4.1 a month): 106 days all three indices,
99 days two — the legs are highly correlated. Day versions lose on every index in every period (spread / commission at 1x notional; extremes neither
revert nor continue reliably). Shorts lose the validation year on every index (Nasdaq trended up). "Pass so far" = PF, dev / val, best-5-days and MC;
random control, 2x cost, buy & hold and native confirmation not yet run.
Nothing installed or pushed.

## Addendum 1: trailing stop + re-entry (long only, declared before results; TRAIL.json, trail.py)
| Version (3-index basket) | Trades | /month | /week | /day | Distinct days/month | Total R | PF | Win | Closed DD R | dev / val / OOS R | Verdict so far |
|---|---|---|---|---|---|---|---|---|---|---|---|
| No trail (raw, above) | 676 | 7.64 | 1.76 | 0.35 | 4.1 | +65.0 | 1.54 | 66.0% | 15.8 | +50 / +3.7 / +11.1 | below target |
| Trail 0.5 ATR, 15:55 entries | 1,041 | 11.8 | 2.71 | 0.54 | 5.5 | -5.6 | 0.95 | 36.8% | 14.9 | +0.4 / +2.8 / -8.7 | FAIL |
| Trail 1.0 ATR, 15:55 entries | 964 | 10.9 | 2.51 | 0.50 | 5.2 | +1.4 | 1.01 | 45.6% | 26.0 | +0.8 / +7.3 / -6.8 | FAIL |
| **Trail 1.5 ATR, 15:55 entries** | 874 | 9.88 | **2.27** | 0.45 | 4.9 | **+38.3** | 1.20 | 55.6% | 23.5 | +26.3 / +5.3 / +6.7 | **passes so far** |
| Trail 0.5 / 1.0 / 1.5 ATR, entries every 30 min | 4,185 / 3,033 / 2,586 | 47 / 34 / 29 | 10.9 / 7.9 / 6.7 | - | 13-15 | -66 / -43 / -44 | 0.84-0.90 | - | 51-66 | negative | FAIL |

Trail 1.5 legs: USTEC +41.1R PF 1.17, US500 +36.0R PF 1.22, US30 +37.7R PF 1.24 (full notional each). Without 5 best days +9.5R.
MC on the basket: resample 2.3%; randomize 82.5% with the policy's +0.05R per trade, but 0.0% when that extra cost is scaled to the 1/3 position size
(0.0167R) — the fair reading for a 1/3-notional basket (disclosed; the legs at full size: randomize 1.9 / 2.0 / 0.2%, resample 13.3 / 10.3 / 7.2%).
Trailing stops cut the edge: every version earns less than the no-trail basket; intraday re-entries lose. 6 versions tested (selection disclosed).
Not yet: random control, 2x cost, buy & hold, native confirmation (trail + three symbols).
