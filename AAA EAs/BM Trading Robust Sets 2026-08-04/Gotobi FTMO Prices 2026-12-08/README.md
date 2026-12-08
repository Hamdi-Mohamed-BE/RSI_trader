# Gotobi on FTMO prices, 2026-12-08

Owner: "let's do 1 and 2 now" (1 = check Gotobi on FTMO's own USDJPY prices).

## Method
- **EA:** the research EX5 v1.20 with the MAIN inputs. Native MT5, $10k, 0.5%, 150 ms delay. `run.py`, results in `RESULTS.json`.
- **Prices:**
  - `USDJPY.ftmo`: a read-only export from the owner's FTMO terminal (FTMO vs Exness 2026-11-24), converted to UTC. Real ticks run 2026-09-21 → 11-20; M1 bars from 2021-06.
  - `USDJPY.duka`: Dukascopy real ticks.
- **Commission:** the custom symbols record none. FTMO USDJPY commission is $2.5 per lot per side (about 0.75 pip per round trip): first assumed, then MEASURED from the owner's FTMO deals (below).
- **Runs:**
  - Model 4 (real ticks), 2026-09-22 → 11-20.
  - Model 1 (M1 OHLC) on both price sources, 2021-07 → 2026-11-20.
- **Model 1 is optimistic for a 12-pip stop.** Dukascopy gives +3.6 pips under Model 1 vs +2.6 under Model 4 (2016-26). So compare FTMO with Dukascopy within the same model, not across models.

## Results
| Run | Trades | /month | /day | Pips / trade | After assumed commission | Win % |
|---|---|---|---|---|---|---|
| FTMO real ticks, 2 months | 11 | 3.7 | 0.18 | +12.38 | +11.59 | 81.8 |
| Dukascopy real ticks, same 2 months | 11 | 3.7 | 0.18 | +12.72 | +12.72 | 81.8 |
| FTMO M1 2021-07 → 2026-11 | 383 | 5.9 | 0.27 | +3.11 | +2.39 | 55.9 |
| Dukascopy M1, same period | 386 | 5.9 | 0.27 | +3.60 | +3.60 | 58.8 |

**Trade matching:**
- Same days: 11/11 (real ticks) and 383/386 (M1). FTMO is closed on Dec 25.
- On 369/383 days the trade closes on the same side of the entry price (profit or loss) at both brokers.
- FTMO's prices give 0.34 pip (real ticks) and 0.53 pip (M1) less per trade before commission.

**Per year (M1, pips per trade):**

| Year | FTMO, no commission | FTMO, after commission | Dukascopy |
|---|---|---|---|
| 2021 (half year) | −0.54 | −1.10 | +1.53 |
| 2022 | +5.34 | +4.68 | +5.43 |
| 2023 | +3.18 | +2.47 | +3.02 |
| 2024 | +3.61 | +2.85 | +4.10 |
| 2025 | +3.83 | +3.08 | +4.59 |
| 2026 | +1.18 | +0.39 | +1.67 |

## Verdict
**The edge survives on FTMO prices, but thinner.**
- FTMO costs about 0.5 pip per trade in price plus about 0.75 pip of assumed commission.
- Scaled to the realistic Model 4 level (Dukascopy +2.6), expect roughly +1.3 to +1.5 pips per trade on FTMO, versus +2.6 on Dukascopy.
- 2026 on FTMO is about break-even after commission: +0.39 pips per trade on the optimistic M1 model.
- The last 2 months were strong at both brokers: 9 of 11 trades won.

**Commission measured (read-only, `commission.py` -> `COMMISSION.json`):** the owner's FTMO deals since 2025-01-01, commission / lots per deal (entries and exits).
- USDJPY: 10 deals, median $2.51 per lot per side (range $2.50-2.52). The assumed $2.5 is right, so every number above stands.
- XAUUSD: 20 deals, median $3.0 (min $2.0). US100: 37 deals, $0.
- Only these aggregates were read and saved; no login, balance or P&L.

The profile simulation used Dukascopy pips minus the same $2.5 commission, but not FTMO's extra 0.5-pip price gap. The Gotobi lane in that simulation is therefore about 0.5 pip × 349 trades ≈ 15R too optimistic over 5 years. That is about 20% of the lane's +78R, and the lane stays positive.
