# ETH 30-day trend raw (Algovibes 2xy1bswjIyQ) - native MT5 2026-12-23: RAW PASS for long/flat (LF); his long/short = flat validation year

Rules frozen in RULES.md first. Exness ETHUSD CFD, native Model 1, H1 chart, $10k, 150 ms, 2020-01-01 -> 2026-12-19, audited BTC TSM EA unchanged
(1x equity notional at each flip, no stop, no resizing). 1R = 1% of balance at entry (no stop, so R = percent of balance; compounding in $).
Every weekday has trades (Friday 29 / 9 opens in MAIN / LF): the 2026-12-22 tester holiday-session issue does not affect this run.

| Version | Trades | /month | /day | R | Return % | PF (R) | Win % | Closed DD R | Equity DD (MT5 relative) | Swap $ |
|---|---|---|---|---|---|---|---|---|---|---|
| MAIN long/short (his rule) | 181 | 2.17 | 0.071 | +610.8 | +5,414% | 2.20 | 33.1 | 84.6 | 70.6% | -32.7k |
| LF long/flat | 90 | 1.08 | 0.035 | +523.7 | +4,075% | 3.45 | 34.4 | 43.8 | 55.7% | -38.8k |
| Buy & hold (1 trade) | 1 | - | - | +413.5 | +413% | - | - | - | 91.5% | -66.0k |
| Random long/flat seed 1 | 62 | 0.74 | 0.024 | +376.8 | +1,049% | 2.78 | 59.7 | 44.5 | 51.8% | -16.1k |
| Random long/flat seed 2 | 60 | 0.72 | 0.024 | +30.8 | -36% | 1.10 | 55.0 | 119.4 | 89.8% | -5.0k |

| Window (R / PF / trades) | MAIN | LF |
|---|---|---|
| Dev 2020-01 -> 2023-12 | +361.4 / 2.26 / 101 | +361.3 / 4.59 / 50 |
| Val 2023-12 -> 2024-12 | +0.2 / 1.00 / 28 | +33.6 / 1.69 / 14 |
| OOS 2024-12 -> 2026-12 | +249.2 / 3.34 / 52 | +128.8 / 3.00 / 26 |
| Last 12 months | +94.4 / 2.35 / 33 | (16 trades) |

Years R, MAIN: 2020 +128.1, 2021 +219.4, 2022 +36.5, 2023 -22.7, 2024 +16.8, 2025 +162.3, 2026 +70.3. LF: +141.0 / +242.1 / -26.2 / +4.5 / +52.7 / +97.1 / +12.6.
MAIN: longs +523.7R, shorts +87.2R; MC resample red 0.4%, randomize 0%. Graph: BALANCE.png (cumulative R).

Verdict: the rule beats buy & hold (which pays $66k swap and sits through a 91.5% equity drawdown) and both random controls, in every window for LF.
His long/short version is flat in the validation year (2024). Caveats: equity drawdown 56-71% at 1x notional (not tradeable as is in a prop account);
2020-21 bull run is ~60% of the R; 90 trades in 7 years; CFD swap is large; no stop. Survivor: LF, next step would be volatility targeting (as in
the BTC study, which cut drawdown) - owner decision. Nothing installed or pushed.
