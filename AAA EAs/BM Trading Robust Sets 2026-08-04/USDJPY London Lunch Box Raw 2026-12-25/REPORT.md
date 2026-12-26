# USDJPY London lunch box - raw result (2026-12-25): FAILS the raw gate (recent years lose)
Rules RULES.md (YouTube short AjC2XuN2Tw0). Native MT5 Model 1, USDJPY.exm1, 1% risk, $10k, 2020-01-01 -> 2026-12-19. RESULTS.json, BALANCE.png.

| Version | Trades | /month | /day | R | PF | Win | Max DD | dev / val / OOS R | last 12 m | without best 5 days |
|---|---|---|---|---|---|---|---|---|---|---|
| MAIN (OCO) | 1,733 | 20.7 | 0.95 | +205.2R | 1.24 | 41.5% | 39.6R | +184.8 / +37.6 / -17.2 | -9.1R | +132.6R |
| BOTH (no OCO) | 2,454 | 29.4 | 1.35 | +218.9R | 1.18 | 40.8% | 58.1R | +172.0 / +83.2 / -36.3 | -34.9R | +117.9R |
| Random hour 1 | 1,511 | 18.1 | 0.83 | +17.5R | 1.03 | 42.4% | 41.7R | +49.2 / -29.7 / -1.9 | -11.0R | -24.7R |
| Random hour 2 | 1,480 | 17.7 | 0.81 | -71.6R | 0.87 | 41.4% | 79.0R | -34.4 / -18.0 / -19.3 | -16.4R | -104.3R |

MAIN years: 2020 +26.4, 2021 +58.6, 2022 +64.0, 2023 +33.2, 2024 +43.5, 2025 -3.7 (PF 0.97), 2026 -16.8R (PF 0.86). Longs +96.7R / shorts +108.5R.
Claim reproduced (~21 trades/month, strong 2021-24); the creator's own hint that 2025-26 look different is confirmed. The 11-13 London box beats random hours clearly,
but the edge has been gone for two years -> FAILS (OOS negative). Not added; MC / cost stress not run. Correlation with G7 / USDJPY London not measured.
