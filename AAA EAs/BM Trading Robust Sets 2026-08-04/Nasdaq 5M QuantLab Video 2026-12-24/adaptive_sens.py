import importlib.util, json
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('ad', H / 'adaptive.py'); src = (H / 'adaptive.py').read_text(encoding='utf-8').split('out = {}')[0]; G = {'__file__': str(H / 'adaptive.py'), '__name__': 'x'}; exec(src, G)
res = {}
for k in ('CUR', 'VC_DION', 'CUR@dkm1'):
    L = G['ledger'](k); d = np.array([q[3] for q in L]); r = np.array([q[2] for q in L])
    for n in (20, 60, 120, 250):
        for lo, hi in ((0.67, 1.5), (0.5, 2.0), (0.33, 3.0)):
            f = np.ones(len(L))
            for i in range(n, len(L)): f[i] = min(hi, max(lo, d[i] / np.median(d[i - n:i])))
            v = r * f; eq = np.cumsum(v); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max())
            dev = [i for i, q in enumerate(L) if q[0] < G['ep']('2023-12-19')]; vd = v[dev]; ed = np.cumsum(vd); ddd = float((np.maximum.accumulate(np.r_[0, ed])[1:] - ed).max())
            res[f'{k}|{n}|{hi}'] = dict(R=round(float(v.sum()), 1), R_norm=round(float(v.sum() / f.mean()), 1), dd=round(dd, 1), r_dd=round(float(v.sum()) / dd, 2), dev_r_dd=round(float(vd.sum()) / ddd, 2))
    v = r; eq = np.cumsum(v); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()); res[f'{k}|fixed'] = dict(R=round(float(v.sum()), 1), dd=round(dd, 1), r_dd=round(float(v.sum()) / dd, 2))
for a, b in res.items(): print(a, b)
(H / 'ADAPTIVE_SENS.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
