# ICT Killzone Sweep raw test (frozen 2026-12-30, before any run)
Owner 2026-12-30: "find info about ICT killzones" -> "yes run the raw test on FTMO prices on nasdaq and gold".
ICT has no single published rule set; this is ONE common mechanical reading (LiteFinance / TradingView killzone guides: Asian range, then a London / New York
sweep of one side and a reversal). Times = New York clock (UTC data, US DST rule).
1. Asian range = high / low of the M1 bars 20:00 -> 24:00 NY of the previous evening (Monday: Sunday evening). Fewer than 60 M1 bars -> no trading that day.
2. Killzones: London 02:00 -> 05:00 NY, New York 07:00 -> 10:00 NY. Each is checked on closed M5 bars that open inside the killzone.
3. Sweep: an M5 bar trades above the Asian high (or below the Asian low) inside the killzone.
4. Entry: the first later-or-same M5 bar that CLOSES back inside the Asian range after that sweep -> market order opposite the sweep at the bar close
   (high swept -> sell, low swept -> buy). If both sides were swept, the high side is checked first.
5. Stop = the sweep extreme (highest high / lowest low of the killzone M5 bars up to the signal bar). Target = 2R. Risk $1,000 (1% of $100k, fixed, lots rounded down).
6. At most one trade per killzone, one position at a time (a NY setup is skipped while a London trade is open). Time exit 15:55 NY. Mon-Fri.
Data / costs: US100.h20 (FTMO US100 prices, Dukascopy before 2021-09-20, FTMO swaps, commission 0); XAUUSD.ftm2 (FTMO gold) with 2021 from XAUUSD.d21 (Dukascopy:
FTMO 2021 gold has bad spikes), commission $6 / lot round trip subtracted. Native MT5 Model 1, $10M deposit (Addendum 1: the $100k runs were wiped out in 2021-22 and stopped; $10M keeps the fixed $1,000 risk to the end), 150 ms, 2020-01-01 -> latest data.
R = net / planned risk at entry (logged by the EA). MAIN only (owner rule): no controls / variants / MC unless asked.
