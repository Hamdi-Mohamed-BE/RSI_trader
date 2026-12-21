# Gold reopen scalp - raw run 2026-12-21 (Exness XAUUSD, every tick based on real ticks, $10k, 1R = 1% of balance)
TESTER LIMITATION: the tester's XAUUSD session table opens at 23:00 UTC all year, but in US summer time (2026-03-08 -> 11-01) gold reopens at 22:00 UTC (18:00 NY):
every summer entry failed with [Market closed] (103 rejected orders). Valid sample = winter months only: 2026-01-02 -> 03-07 and 11-02 -> 12-18 (~4.4 months).
| Unit | Count | /month | R | % | PF | Win | Avg win / loss | Closed DD | Equity DD (MT5) |
|---|---|---|---|---|---|---|---|---|---|
| Trades (entries + reversals + adds) | 144 | ~33 | +27.9R | +29.4% | 1.43 | 36.8% | | 33.0R | 28.4% |
| Sessions (days) | 63 | ~14 | +27.9R | | | 38.1% | +3.37R / -1.36R | | |
By month (R): Jan +6.0, Feb +41.2, Mar (1-7) +12.1, Nov -22.0, Dec -9.5. Best day +14.7R, worst -4.6R. Gross +34.5R, spread costs -$509.
Entries: 63 first trades, 47 reversals, 34 adds; exits 81 trail, 29 time. Recorded spread at the reopen tick median $0.10 (p90 $0.21) vs K median $2.30.
