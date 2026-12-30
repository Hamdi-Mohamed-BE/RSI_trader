"""FTMO USDJPY export Jan-Sep 2021: every bar spread = 50 points (5.0 pips; other months 1-6 points, Dukascopy ~0.3 pip). Prices match Dukascopy (USDJPY2021_CHECK.json).
Repair (frozen before re-running): bars 2021-01-01 -> 2021-10-01 with spread == 50 get FTMO's own median spread for the same UTC weekday-hour, measured on FTMO bars
2021-10-01 -> 2022-12-31. Prices untouched. -> CalyxFTMO2/USDJPY_m1.spfix.bin (original kept), SPREADFIX.json"""
import json, os
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; UTC = timezone.utc; F = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2'
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
a = np.fromfile(F / 'USDJPY_m1.bin', dtype=DT); ep = lambda *x: datetime(*x, tzinfo=UTC).timestamp()
how = ((a['t'] // 86400 + 3) % 7) * 24 + (a['t'] % 86400) // 3600
ref = (a['t'] >= ep(2021, 10, 1)) & (a['t'] < ep(2023, 1, 1)); med = {int(k): int(np.median(a['s'][ref & (how == k)])) for k in np.unique(how[ref])}
bad = (a['t'] >= ep(2021, 1, 1)) & (a['t'] < ep(2021, 10, 1)) & (a['s'] == 50)
other = (a['t'] >= ep(2021, 1, 1)) & (a['t'] < ep(2021, 10, 1)) & (a['s'] != 50)
b = a.copy(); b['s'][bad] = [med.get(int(k), 2) for k in how[bad]]; b.tofile(F / 'USDJPY_m1.spfix.bin')
info = dict(bars_fixed=int(bad.sum()), bars_jan_sep_2021_not_50=int(other.sum()), new_median_spread_pts=int(np.median(b['s'][bad])), ref_median_by_hour=med)
(H / 'SPREADFIX.json').write_text(json.dumps(info, indent=1)); print({k: v for k, v in info.items() if k != 'ref_median_by_hour'})
