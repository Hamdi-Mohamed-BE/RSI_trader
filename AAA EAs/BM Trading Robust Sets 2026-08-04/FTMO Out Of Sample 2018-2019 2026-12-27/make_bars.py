"""Dukascopy real ticks (shared store, CalyxTicks) -> M1 bid bars 2017-10-01 -> 2020-02-01 in the 60-byte custom-symbol format (int64 t_utc, double o,h,l,c, int64 tick_volume, int32 spread).
tick_volume = number of Dukascopy price changes in the minute (floor 20: with fewer the tester skips highs / lows), spread = MEAN tick spread of the minute in the CLONE symbol's points
(US100.ftm2 point 0.01, XAUUSD.ftm2 point 0.001). python make_bars.py USTEC|XAUUSD [from to tag] -> Common\\Files\\CalyxOOS\\US100_duka<tag>_m1.bin | XAUUSD_duka<tag>_m1.bin (default 2017-10-01 2020-02-01, no tag)"""
import os, sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / 'Research Data/Dukascopy Ticks'))
import ticks as TK  # noqa: E402
F = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxOOS'; F.mkdir(parents=True, exist_ok=True)
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
sym = sys.argv[1]; name, pt = {'USTEC': ('US100', 0.01), 'XAUUSD': ('XAUUSD', 0.001)}[sym]
A = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else date(2017, 10, 1); Z = date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else date(2020, 2, 1); TAG = sys.argv[4] if len(sys.argv) > 4 else ''
parts = []; d = A; missing = []
while d < Z:
    t, b, a = TK.load(sym, d)
    if len(t):
        m = t // 60000; i0 = np.r_[0, np.nonzero(np.diff(m))[0] + 1]; e0 = np.r_[i0[1:], len(m)] - 1; n = np.diff(np.r_[i0, len(m)])
        r = np.zeros(len(i0), dtype=DT); r['t'] = m[i0] * 60; r['o'] = b[i0]; r['h'] = np.maximum.reduceat(b, i0); r['l'] = np.minimum.reduceat(b, i0); r['c'] = b[e0]
        r['v'] = np.maximum(n, 20); r['s'] = np.round(np.add.reduceat(a - b, i0) / n / pt).astype(np.int32); parts.append(r)
    elif d.weekday() < 5: missing.append(str(d))
    d += timedelta(days=1)
out = np.concatenate(parts); out.tofile(F / f'{name}_duka{TAG}_m1.bin')
print(sym, A, Z, 'first', datetime.fromtimestamp(int(out['t'][0]), timezone.utc), 'bars', len(out), 'median spread pts', int(np.median(out['s'])), 'median ticks/bar', int(np.median(out['v'])), 'weekdays without ticks', len(missing), missing[:12])
