"""Spread-unit fix (2026-12-26): FTMO XAUUSD has 2 digits (point 0.01) but XAUUSD.ftm2 is cloned from XAUUSD.exm1 with 3 digits (point 0.001), so the exported bar spread (FTMO points)
was read 10x too small in the tester. Multiply the XAUUSD spread field by 10 (US100 / USDJPY / BTCUSD have the same digits on both sides). Original kept as XAUUSD_m1.prespread.bin.
Runs on the clock-fixed file (fix_clock.py first)."""
import os, shutil
from pathlib import Path
import numpy as np
F = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2'; DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
p = F / 'XAUUSD_m1.bin'; o = F / 'XAUUSD_m1.prespread.bin'
if not o.exists(): shutil.copy2(p, o)
a = np.fromfile(o, dtype=DT); a['s'] = a['s'] * 10; a.tofile(p); print('XAUUSD spread x10, median now', int(np.median(a['s'])), 'points of 0.001')
