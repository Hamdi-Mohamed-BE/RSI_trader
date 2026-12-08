"""Dukascopy tick bins -> M1 bid bars data/USDJPY_m1.npy (epoch, o, h, l, c, spread_pips_mean) for the PLB random-entry control."""
import sys
from pathlib import Path
import numpy as np
C = Path(r'C:\Users\hama101\AppData\Roaming\MetaQuotes\Terminal\Common\Files\CalyxDuka'); out = []
dt = np.dtype([('ms', '<i8'), ('bid', '<f8'), ('ask', '<f8')])
for y in range(2016, 2027):
    a = np.fromfile(C / f'USDJPY_{y}.bin', dtype=dt); m = a['ms'] // 60000
    idx = np.flatnonzero(np.diff(m)) + 1; st = np.r_[0, idx]; en = np.r_[idx, len(a)]
    b = a['bid']; sp = (a['ask'] - a['bid']) / 0.01
    o = b[st]; c = b[en - 1]; hi = np.maximum.reduceat(b, st); lo = np.minimum.reduceat(b, st); s = np.add.reduceat(sp, st) / (en - st)
    out.append(np.c_[m[st] * 60, o, hi, lo, c, s]); print(y, len(st), flush=True)
np.save(Path(__file__).with_name('USDJPY_m1.npy'), np.vstack(out)); print('BARS DONE')
