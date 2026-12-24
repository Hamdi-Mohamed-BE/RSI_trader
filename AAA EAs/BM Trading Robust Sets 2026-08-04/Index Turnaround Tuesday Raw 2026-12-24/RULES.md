# Turnaround Tuesday on US30 and US100: raw test (frozen 2026-12-24, before any run)
Owner 2026-12-24: "1" = test our Turnaround Tuesday EA (YELLOW on DE40, `DE40 Turnaround Tuesday Raw 2026-12-21/`) unchanged on US30 and US100 (plan G10 note).
## Rules (unchanged EA, same EX5)
Monday (New York date) 02:05-15:55 NY: buy at market the first time the bid is below the D1 SMA(40) of completed daily closes; $10,000 notional, no stop / target; close Tuesday 15:55 NY.
## Data / assumptions
- US30.exm1 and USTEC.exm1 = Exness's own M1 bars with 24 h sessions (ImportBroker*.mq5, `Nasdaq EAs On Other Indices 2026-12-23/`), because this week the tester applies the Christmas
  session table to all history on the real symbols. Native MT5 Model 1 (M1 OHLC), 150 ms, $10,000, 2020-01-01 -> 2026-12-19 excl. (owner rule: tests from 2020).
- The custom symbols charge no commission: Exness per lot round trip subtracted in the analysis (US30 $0.626, USTEC $0.625, measured). Swap from the cloned symbol spec.
- D1 bars = broker (UTC) days. 1R = $100 = 1% of the starting balance (no stop, fixed notional).
- Windows from data_split: development 2020-01-01 -> 2023-12-19, validation -> 2024-12-19, OOS -> 2026-12-19; last 12 months diagnostic.
## Runs
MAIN first (owner: drop bad ideas early). If it is not clearly bad: controls OTHERDAY2/3/4, NOSMA, random-entry (200 copies), three-way MC, 2x cost, buy & hold.
## Gate (same as DE40): PF >= 1.15, dev and val > 0, positive without the 5 best days, >= 1 trade a month, beats the controls, random-entry p <= 0.10, MC resample <= 5% / randomize <= 10%, 2x cost > 0.
