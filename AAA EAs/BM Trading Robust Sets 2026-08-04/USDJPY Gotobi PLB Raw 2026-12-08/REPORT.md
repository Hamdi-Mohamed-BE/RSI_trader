# USDJPY raw tests on real ticks: Gotobi fix short (E4) + PLB v4 overnight range breakout (D1-D3), 2026-12-08

Owner: "let's do all usdjpy test on mt5" + "free space and use real data and better data please". Rules: `RULES.md` (frozen before any run, Addenda 1-2).
Research only. Nothing installed, no live terminal touched, not pushed.

## Data and method
- **Dukascopy USDJPY real ticks**, 2016-01-03 → 2026-12-04. 281.8M ticks (only bid/ask changes kept), median spread 0.3-0.4 pip.
  - Downloaded with dukascopy-node (owner-approved). Hashes per year are in `data/MANIFEST.json`.
  - Imported as the custom symbol `USDJPY.duka` in the isolated tester (specs cloned from Exness USDJPY, UTC clock, 24 h sessions). 4.06M M1 bars.
- Native MT5 **Model 4 (every tick based on real ticks)**, $10,000, 150 ms delay. Windows: dev 2016-01-04 → 2023-12-05 / val → 2024-12-05 / OOS → 2026-12-05.
- **Costs:** the real Dukascopy spread is in every fill. No commission on the symbol. Stress tests: +0.7 pip round-trip commission and +0.4 pip (2x the median spread).
  - The pipeline's `cost_stress` multiples show no change because recorded costs are 0; I used the pip stresses instead.
- **R:** net P&L / (risk % x balance before the trade).
- **Metrics:** Sharpe = annualised daily, all weekdays. Consistency = % of profitable months. Equity DD = MT5 relative.
- **Disk:** archived 30 GB of old tester reports (tar.gz, verified) and deleted tester caches: 9.7 → 34 GB free. The tick bins (6.6 GB, `Common\Files\CalyxDuka`) are kept.

**Build fixes before valid results (Addenda 1-2).** Invalid runs are kept in `native-INVALID-sessions/` and `native-INVALID-v110/`.
- The cloned Exness session table blocked the 22:00 London closes, so PLB held trades over weekends (422k rejected requests).
- With 24 h sessions it still held 35 trades:
  - DST-gap Fridays, when the week ends at 21:00 London;
  - year-end days, when the tester's quotes stopped at about 21:52 UTC.
- EA v1.20: on Fridays, Dec 24 and Dec 31, flat at 16:30 New York; no setup on Dec 25 / Jan 1. After this: 0 trades held over 20 h.
- Gotobi gave the same 782 trades on every build.

## Results (all native, 2016-01 → 2026-12)

| Version | Trades | /month | /day | Total R | PF | Win % | Pips/trade | Return | Equity DD | Balance DD | Sharpe | Consistency | Win / loss streak (avg, max loss) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Gotobi MAIN** (0.5% risk) | 782 | 5.97 | 0.27 | +168.0 | 1.83 | 58.8 | +2.60 | +129.4% | 5.9% | 3.9% | 1.81 | 67.4% | 2.6 / 1.8, max 9 |
| Gotobi same trade every weekday | 2,841 | 21.7 | 1.00 | +219.9 | 1.25 | 50.8 | +0.93 | +191.0% | 13.7% | 13.5% | 1.31 | 64.4% | 2.1 / 2.0, max 11 |
| **PLB MAIN** (1% risk) | 2,693 | 20.6 | 0.95 | +98.3 | 1.10 | 46.0 | +1.19 | +132.1% | 31.9% | 31.3% | 0.55 | 52.3% | 1.8 / 2.1, max 12 |
| PLB NOOCO | 3,433 | 26.2 | 1.21 | +128.3 | 1.10 | 45.2 | +1.05 | +194.7% | 37.3% | 36.6% | 0.60 | 54.5% | max 14 |
| PLB T2R (2R target) | 2,693 | 20.6 | 0.95 | +80.0 | 1.08 | 46.6 | +1.10 | +98.2% | 21.5% | 21.1% | 0.49 | 53.8% | max 12 |
| PLB TOKYO (00-07 UTC range) | 2,737 | 20.9 | 0.96 | +123.0 | 1.11 | 44.7 | +1.24 | +186.6% | 29.9% | 28.8% | 0.61 | 50.8% | max 12 |
| PLB NARROW | 1,418 | 10.8 | 0.50 | +79.9 | 1.13 | 43.8 | +1.88 | +100.7% | 26.8% | 26.0% | 0.52 | 51.9% | max 10 |
| PLB NY22 (flat 22:00 New York, holds overnight) | 2,743 | 20.9 | 0.96 | +172.1 | 1.16 | 45.4 | +2.75 | +373.8% | 25.4% | 23.4% | 0.93 | 58.3% | max 10 |
| PLB RAND1 (one random side) | 1,687 | 12.9 | 0.59 | +38.5 | 1.06 | 44.8 | +1.30 | +33.5% | 33.9% | 32.7% | 0.26 | 46.2% | max 12 |
| PLB RAND2 | 1,735 | 13.2 | 0.61 | +33.9 | 1.05 | 44.3 | +0.54 | +27.8% | 34.5% | 32.8% | 0.23 | 50.8% | max 12 |

**Split (R / PF / trades)**

| Version | Dev 2016-23 | Val 2023-24 | OOS 2024-26 | Last 12 months |
|---|---|---|---|---|
| Gotobi MAIN | +116.4 / 1.89 / 567 | +13.8 / 1.52 / 71 | +37.8 / 1.85 / 144 | +9.5 / 1.49 / 73 |
| PLB MAIN | +59.9 / 1.08 / 1,945 | +11.4 / 1.12 / 249 | +27.0 / 1.16 / 499 | +2.4 / 1.03 / 248 |
| PLB NY22 | +115.0 / 1.15 / 1,985 | +22.6 / 1.24 / 253 | +34.5 / 1.19 / 505 | +4.1 / 1.04 / 250 |
| PLB TOKYO | +60.5 / 1.07 / 1,982 | +23.2 / 1.24 / 252 | +39.4 / 1.21 / 503 | +10.7 / 1.11 / 250 |

**Years (R)**

| | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Gotobi MAIN | +16.6 | +13.6 | +6.6 | +13.5 | +13.4 | +6.6 | +28.6 | +16.4 | +19.9 | +24.8 | +8.0 |
| PLB MAIN | +1.2 | +2.8 | +0.4 | −12.2 | +27.1 | +16.3 | +21.9 | +1.4 | +16.9 | +23.0 | −0.5 |
| PLB NY22 | +13.8 | +3.2 | +9.7 | −2.3 | +30.2 | +33.8 | +26.3 | +3.3 | +24.3 | +29.5 | +0.4 |

**Costs (total R):**

| Version | As tested | + 0.7 pip commission | + 0.4 pip spread | Both |
|---|---|---|---|---|
| Gotobi MAIN | 168.0 | 122.4 | 141.9 | **96.3** |
| Gotobi every weekday | 219.9 | 54.2 | 125.2 | −40.5 |
| PLB MAIN | 98.3 | 43.2 | 66.8 | 11.7 |
| PLB NY22 | 172.1 | 117.6 | 141.0 | 86.5 |
| PLB RAND1 | 38.5 | 4.6 | 19.1 | −14.9 |

![balance](BALANCE.png)

## E4. Gotobi: PASSES every raw gate
- **Gotobi days vs other weekdays** (Python subsets of the native every-weekday ledger; 782 = the native MAIN trades exactly):

  | | Pips / trade | t | Win % | Trades |
  |---|---|---|---|---|
  | Gotobi days | +2.60 | 6.19 | 58.8 | 782 |
  | Other weekdays | +0.29 | 1.2 | 47.7 | 2,059 |

- **10,000 random calendars** (same number of days per year): mean +0.99, p95 +1.54, best +2.36 pips vs real +2.60. p < 0.0001. The 200-copy random-entry control also gives p < 0.005.
- **Calendar shifted by ±1 / ±2 JP business days:** +0.45 to +0.64 pips. The effect is tied to the exact fix dates.
- Every year 2016-2026 is positive. Dev / val / OOS all positive. MC resample 0% red, randomize 0% red. Without the best 5 days +143.5R.
- **D3:** daily correlation with USDJPY London Open Momentum is 0.005 (239 shared days, 42% same direction). It is diversifying: a 30-minute morning short, never open at the same time as London.
- **Video claim reproduced** (Dukascopy 2016-01 → 2026-10): +2.35 pips, 58% win, about 70 trades a year, every year positive, best random calendar +2.01, about 5% a year at 0.5%, DD 5.7%.
  - We got +2.60 pips, 58.8%, 71 a year, best random +2.36, and 3.9-5.9% DD.
  - With 0.7 pip commission: +1.9 pips (claim +1.65); about +5.6% a year simple at 0.5% risk.
- **Caveats:**
  - The edge is small in pips (2.6 vs a 12-pip stop). The fill quality at 00:55 UTC on a real broker decides it.
  - Our Exness USDJPY costs are unknown at that hour; check the live spread.
  - One day skipped (2024-08-05: spread wider than the stop).
  - 2026 is the weakest recent year (+8.0R; last 12 months PF 1.49).
  - The other weekdays are also slightly positive before costs (a general Tokyo-morning drift); they lose after costs.

## D. PLB v4: FAILS the raw gate (MAIN)
- **MAIN** (assumed rules: 22:00-07:00 London range, OCO stops, opposite-edge stop, flat 22:00 London, 1%):
  - PF 1.10 (< 1.15).
  - MC randomize 97.9% red (fail). Resample 3.3%.
  - Weak last year (+2.4R) and 2019 −12.2R. Equity DD 31.9%.
  - Passes: dev / val / OOS positive, random-side controls beaten (+98 vs +39 / +34R), random-entry p 0.065, best-5-days.
- **Claim not reproducible:** 703 trades (about 78 a year) vs our 245 a year. PLB v4 must have a filter we don't know.
  - NARROW (about 129 a year) is still PF 1.13.
- **Sensitivities:**
  - Only NY22 (hold to 22:00 New York, i.e. 03:00 London, overnight, swap −$7.5k included) passes the numeric checks: PF 1.16, MC 0.1 / 3.5% red, +86.5R after both cost stresses. But the last 12 months is +4.1R, PF 1.04, and it is a post-hoc pick out of 5 sensitivities. Lead only, not a survivor.
  - TOKYO: PF 1.11, randomize 75.9% (fail).
- **D3:** PLB MAIN overlaps USDJPY London Open Momentum: daily correlation 0.34, 705 shared days, 74.6% same direction. It is largely the same London-open breakout idea we already run. D3 multi-firm added value was not run (no PLB version passes).

## Buy and hold USDJPY (Exness spec on the same ticks, swap included)
- All +27.1% (DD 21.1%). Dev +20.4%, val +2.2%, OOS +6.3%, last 12 months +3.5% (DD 6.5%).
- Gotobi (+129%, DD 5.9%) and PLB MAIN (+132%, DD 31.9%) both beat it.

## Recommendation
- **Gotobi survives to the next stage.** It is a fixed calendar rule with almost nothing to tune (entry / exit minute, stop).
  - Next useful steps (owner decision):
    1. a check on Exness / FTMO USDJPY prices at 00:55 UTC (live spread and fills);
    2. adding it as a lane to the Best 1-Step multi-firm sim (correlation about 0 with the profile's USDJPY);
    3. Bear review.
  - No optimisation is needed or proposed.
- **PLB:** rejected as assumed. NY22 is a lead only; the real PLB v4 rules are needed to test the claim.

Files: `study.py` (ea / native / controls / report / d3 / buyhold), `extras.py`, `RESULTS.json`, `EXTRAS.json`, `CONTROLS.json`, `D3.json`, `BALANCE.png`,
`EA/` (v1.20 source + EX5; v1.00 / v1.10 copies), `data/` (duka.py, bars.py, MANIFEST.json, USDJPY_m1.npy), `diag/` (tick-count + debug runs), `native/`.
Import scripts: `_Backtests/MT5-DMC-20260811/MQL5/Scripts/CalyxDuka/ImportDuka.mq5`, `FixSessionsDuka.mq5`.
