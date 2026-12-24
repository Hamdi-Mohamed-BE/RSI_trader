# Best 1-Step + ETH 30-day trend lane (2026-12-23) - STOPPED by the owner

Rules / variants frozen in study.py (assumed stop K x D1 ATR14; raw rule has none). Streams in STREAMS.json. Challenge sims finished (FTMO 1-Step $100k 0.5%, guard as installed, MC 2,000, 2020-01-01 -> 2026-12-15);
funded sims STOPPED by the owner before they finished ("stop eth versions").

| Version | Profile R | Closed DD R | Pass <=30/60/90/180 d | Lost | Median d | No guard <=180 d / lost |
|---|---|---|---|---|---|---|
| CUR installed 12 EAs | +1,016.8 | 40.9 | 17.9/49.1/70.5/90.1% | 7.1% | 57 | 83.4 / 16.2% |
| ELF3 + ETH long/flat, 3 ATR | +1,055.7 | 38.3 | 12.4/38.3/61.4/89.7% | 5.2% | 68 | 84.5 / 14.5% |
| ELF2 2 ATR | +1,077.8 | 38.4 | 12.4/38.2/61.3/89.5% | 5.3% | 68 | 84.7 / 14.4% |
| ELF4 4 ATR | +1,045.5 | - | 12.5/38.4/61.6/89.7% | 5.4% | 68 | 84.5 / 14.7% |
| ELS3 long/short, 3 ATR | +1,059.0 | 38.8 | 10.3/31.6/55.1/87.8% | 5.7% | 75.5 | 83.5 / 15.3% |
| ESW3 ETH replaces Selective V3 | +1,046.5 | 38.3 | 12.2/37.8/61.2/89.5% | 5.2% | 68 | 84.2 / 15.0% |

Guarded: fewer lost challenges but ~11 days slower. Not built. Funded not measured.
