"""M1 bid + ask OHLC from the Dukascopy tick store (2020-01-01 -> 2026-12-21 excl.). python bars.py XAUUSD USTEC"""
import importlib.util, sys
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('ticks', H.parents[1] / 'Research Data/Dukascopy Ticks/ticks.py'); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)
for sym in sys.argv[1:]:
    out = []; d = date(2020, 1, 1)
    while d < date(2026, 12, 21):
        t, b, a = T.load(sym, d); d += timedelta(days=1)
        if not len(t): continue
        k = t // 60000; i = np.r_[0, np.nonzero(np.diff(k))[0] + 1]; e = np.r_[i[1:], len(k)] - 1
        out.append(np.column_stack([k[i] * 60, b[i], np.maximum.reduceat(b, i), np.minimum.reduceat(b, i), b[e], a[i], np.maximum.reduceat(a, i), np.minimum.reduceat(a, i), a[e]]))
    m = np.concatenate(out); np.save(H / 'bars' / f'{sym}_m1.npy', m); print(sym, len(m), flush=True)
