# Top Stocks System - 2000 extension (owner 2026-12-30 "let's do it from 2000 too"), written before any 2000 result
Same RULES.md MAIN rules (top 3 by market cap, monthly, buy and hold, 0.05% cost, dividends reinvested), period 2000-01-03 -> latest. Data: prices from 1999 (prices2000/, Yahoo).
LIMITS (disclosed): (1) SEC XBRL share counts start 2007-2009. First idea (earliest count held constant back to 2000) gave false ranks (AIG #1 in 2000: bailout issuance + 1:20 reverse split)
-> owner chose: share counts from the COVER PAGE of every 10-K / 10-Q 1999-2010 for the 70 candidates (union of the crude top 40 per year; sec_cover.py), as of the filing date;
a value > 3x off both neighbours (split-corrected) is dropped. Non-candidates keep the constant earliest count (they are outside the crude top 40, so they cannot reach the top 3). (2) 465 of 1,242 members since 1999 have no Yahoo prices (delisted / acquired; e.g. Lucent, AOL / Time Warner, Sun, Nortel, JDSU,
old Dell, old EMC) -> they can never be picked = survivorship bias in favour of the system. Check: yearly top lists vs the known year-end largest US companies before use.
Benchmarks: SPY from 2000, QQQ from 2000 (both Yahoo total return).
