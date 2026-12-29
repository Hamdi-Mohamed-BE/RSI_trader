# Gold NightFollow stage B in Current 12 / Steady 12 (2026-12-29)

Owner: "run profile sim with stage B version replacing RSI VWAP and find best way to add it". NightFollow is LIGHT GREEN; stage B is NOT pipeline-qualified (walk-forward failed).

- Lane: native MT5 run of stage B (`Gold NightFollow Optimization 2026-12-28/stageB/native_pick.py`; EA got InpTrailATR / InpTrailStartR, defaults off = raw):
  reference 14:00 NY, entry 02:00 NY, follow, 1.5% stop, trail 1 daily ATR from +0.5R, out 14:00 NY. 2020-26: 1,776 trades +88.8R PF 1.27 DD 6.5R (engine +90.5R).
  Profile lane (2022-01-03 -> 2026-12-15, weekend / holiday flat, FTMO $6/lot): 1,267 trades +53.1R PF 1.22. Daily corr: profile 0.16-0.18, RSI VWAP 0.00, other gold EAs 0.37.
- Sim: `study.py lanes_b` + `sims_b` (steps.py copied here = STEPS S5 engine: FTMO 1-Step $100k guarded NEW_US2, 0.5% both phases, FTMO prices + real swaps, weekday starts 2022-01-03 -> 2025-12-15,
  single paths from 2022 / 2024 / 2026). STEPS.json, LANES_B.json, PROFILE_SIMS_B.png.

| Profile / version | Trades | R | PF | DD | Pass <=60 / 180 d | Lost | Median d | Funded lost 12 m | 3 y median | $/month alive | Path 2022 net | Path 2024 | Path 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current as built | 5,824 | +960.8 | 1.49 | 22.8 | 60.4 / 92.3 | 7.7 | 45 | 68.3 | $21.9k | $4,755 | $336.7k | $216.2k | $86.7k |
| Current swap RSI VWAP | 6,828 | +996.0 | 1.47 | 26.8 | 55.0 / 90.6 | 9.4 | 50 | 55.0 | $38.5k | $4,254 | $273.7k | $187.7k | $80.4k |
| Current add | 7,091 | +1,013.9 | 1.46 | 26.2 | 55.8 / 92.4 | 7.6 | 50 | 57.6 | $34.6k | $4,322 | $273.3k | $183.6k | $77.8k |
| Current swap Selective V3 | 7,015 | +1,006.7 | 1.46 | 27.4 | 56.3 / 92.8 | 7.2 | 51 | 56.9 | $34.9k | $4,369 | $274.8k | $186.9k | $77.3k |
| Current swap ORB VP VC | 6,971 | +986.1 | 1.46 | 29.4 | 55.5 / 92.2 | 7.8 | 51 | 59.7 | $31.3k | $4,435 | $274.3k | $184.3k | $72.7k |
| Steady as built | 5,971 | +965.0 | 1.49 | 21.7 | 59.8 / 100 | 0 | 50 | 0 | $186.8k | $5,193 | $314.2k | $176.2k | $53.8k |
| Steady swap RSI VWAP | 6,975 | +1,000.2 | 1.47 | 26.3 | 51.6 / 95.4 | 0 | 59 | 0 | $159.3k | $4,429 | $261.9k | $159.4k | $47.8k |
| Steady add | 7,238 | +1,018.1 | 1.46 | 25.3 | 53.7 / 98.0 | 0 | 57 | 0 | $167.9k | $4,667 | $278.4k | $166.9k | $46.6k |
| Steady swap Selective V3 | 7,162 | +1,010.9 | 1.46 | 24.3 | 53.5 / 98.5 | 0 | 57 | 0 | $166.1k | $4,617 | $277.7k | $164.1k | $48.4k |
| Steady swap ORB VP VC | 7,118 | +990.3 | 1.46 | 26.6 | 53.5 / 96.8 | 0.4 | 57 | 3.4 | $164.4k | $4,570 | $270.9k | $161.3k | $47.8k |

Result: NightFollow adds R to the stream (+25 to +53R) but also drawdown (+2 to +7R) and more simultaneous gold risk (the guard's 2.5% open-risk cap and daily reserve then block more entries):
- Steady 12: every version is worse on every metric -> keep as built.
- Current 12: fewer funded accounts lost (55-60% vs 68%) and higher 3-year median, but slower passing, less paid per month and every single path (2022 / 2024 / 2026) ends with less money.
  Best of the Current versions = swap Selective V3 (pass 92.8%, lost 7.2%). Mixed -> not a clear improvement.
Recommendation: do not add NightFollow to either profile. Nothing built.
