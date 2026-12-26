# USDJPY London lunch box - raw test (frozen 2026-12-25, before any run)
Source: YouTube short AjC2XuN2Tw0 (Alpha Unpacked, "USDJPY at London Lunch Made $21,796"), transcript via saveto.ai. Idea credited to a 2004 study of EBS yen trades (quiet London lunch, loud NY open).
Creator's claim: MT5 real ticks Jun 2021 -> Nov 2026, 1,371 trades, +$21,796 at $100 risk per trade (~+218R); hints 2025-26 weaker; 12 Jun 2024 chart vs account mismatch.

## Rules (as spoken)
1. Mark the high and low of 11:00-13:00 London time.
2. Buy stop on the high, sell stop on the low, stop loss on the other side of the box.
3. Whatever is still open at 17:00 London, close it. $100 risk per trade (fixed).

## Translation (assumptions, frozen)
- London clock = UTC+0 / +1 (EU DST); server = UTC (USDJPY.exm1). Range = M1 bars 11:00-12:59 London (InpRangeShift 1, 120 bars); orders placed at 13:00 London.
- MAIN = OCO (a fill deletes the other stop): 1,371 trades in ~65 months (~21/month) fits one trade a day. No take profit. Pending orders deleted and trades closed at 17:00 London.
- Sensitivity BOTH = no OCO (a stop-out can fill the other side). Controls: random placement hour (same 4 h hold, same box length) x2.
- Risk 1% of balance per trade, $10k (R from the running balance); creator used fixed $100 (= 1R either way).
Data: USDJPY.exm1 (Exness M1, 24 h copy, spread from bars, no commission, swap from spec), native Model 1, 150 ms, 2020-01-01 -> 2026-12-19.
Windows (data_split): dev -> 2023-12-19, val -> 2024-12-19, OOS -> 2026-12-19; last 12 months. MAIN first; drop early if bad.
