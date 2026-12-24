# S&P 500 only at night (Instagram reel patternexit DhTR-aCRvpr, 2026-12-23): raw test (frozen 2026-12-24, before any run)
Owner: "raw test this as it's". Rule read from the reel's frames (caption "S&P 500 only at night. 3 years of real prices"): buy the S&P 500 at the 4 PM close, sell when it opens
(9:30), every weekday ("that's the whole rule": Mon-Fri). The reel compares it with buying at 9:30 and selling at 4 PM ("2 of the 3 years" the day won); its numbers are not readable.
## Assumptions (frozen)
- Exness US500 CFD via US500.exm1 (Exness M1 bars, 24 h sessions: this week the tester applies the Christmas session table to the real symbol). Native MT5 Model 1, 150 ms, $10,000.
- NIGHT: first tick at/after 16:00 NY buy; first tick at/after 09:30 NY on the next weekday sell (Friday holds the weekend). $10k notional, no stop / target. 1R = $100 (1% of start).
- DAY control: buy 09:30 NY, sell 16:00 NY. Swap from the cloned symbol spec (charged at the 00:00 server rollover); commission $0.25 / lot round trip subtracted (custom symbol charges none).
- Windows: owner standard 2020-01-01 -> 2026-12-19 (data_split dev / val / OOS) + the reel's 3 years (2023-12-19 -> 2026-12-19).
## Gate (raw): PF >= 1.15; dev and val > 0; positive without the 5 best days; beats DAY; MC resample <= 5% / randomize <= 10%; 2x cost > 0; buy & hold (price only) shown.
(A random-entry control is not meaningful: the rule trades every day.)
## Addendum 1 (2026-12-24, after the first run, before any evaluation of results)
The first run traded only 877 of ~1,750 nights: the Exness US500 M1 history has NO bars after 15:58 NY in 2021-2022 (and part of 2020 / 2023), so a 16:00 entry never fired then.
Every year has a 15:58 NY bar on every day -> the "4 PM close" entry (and the DAY exit) is the first tick at/after 15:58 NY (InpCloseMinute = 958, same EX5). First run kept in native-INVALID-1600/.
