import importlib.util, json, os, shutil
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; UTC = timezone.utc; os.environ['RUNMOD'] = 'run2.py'
s = importlib.util.spec_from_file_location('cmp', H / 'compare.py'); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
A, E = datetime(2020, 1, 1, tzinfo=UTC).timestamp(), datetime(2026, 12, 19, tzinfo=UTC).timestamp(); v = []
for k in ('nyc', 'daily'):
    tgt = H / 'native' / f'_x_{k}'; shutil.copytree(H / 'native-spfix' / f'usdjpy-breakout-{k}-ftm5', tgt); v += C.rows(tgt.name, 'USDJPY'); shutil.rmtree(tgt)
v.sort(key=lambda t: t['cl']); out = {'all': C.stats(v, A, E)}
for lab, f in (('full', 1.0), ('half', 0.5)):
    r = np.array([t['R'] for t in v]) * f; e = np.cumsum(r); bal = 1e5; pk = bal; mdd = 0; yrs = {}
    for t, x in zip(v, r): bal *= 1 + .005 * x; pk = max(pk, bal); mdd = max(mdd, 1 - bal / pk); yrs[datetime.fromtimestamp(t['cl'], UTC).year] = bal
    pv = 1e5; yp = {}
    for y in sorted(yrs): yp[y] = round(100 * (yrs[y] / pv - 1), 1); pv = yrs[y]
    out[lab] = dict(R=round(float(e[-1]), 1), ddR=round(float(np.max(np.maximum.accumulate(np.r_[0, e])[1:] - e)), 1), comp_return_pct=round(100 * (bal / 1e5 - 1), 1), comp_dd_pct=round(100 * mdd, 1), years_pct=yp)
print(out); (H / 'SPREADFIX_MIXED.json').write_text(json.dumps(out, indent=1))
