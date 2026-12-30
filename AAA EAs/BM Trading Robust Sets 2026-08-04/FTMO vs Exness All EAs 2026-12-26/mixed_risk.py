import importlib.util, json, os
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; UTC = timezone.utc; os.environ['RUNMOD'] = 'run2.py'
s = importlib.util.spec_from_file_location('cmp', H / 'compare.py'); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
A, E = datetime(2020, 1, 1, tzinfo=UTC).timestamp(), datetime(2026, 12, 19, tzinfo=UTC).timestamp(); out = {}
for feed in ('FTMO', 'EXNESS'):
    v = sorted([t for k in ('nyc', 'daily') for t in C.rows(f'usdjpy-breakout-{k}-{feed}', 'USDJPY') if A <= t['op'] < E], key=lambda t: t['cl'])
    for lab, f in (('full risk (0.5% per slot)', 1.0), ('half risk (0.25% per slot)', 0.5)):
        r = np.array([t['R'] for t in v]) * f; e = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.r_[0, e])[1:] - e))
        bal = 100000.0; peak = bal; mdd = 0.0; yrs = {}
        for t, x in zip(v, r):
            bal *= 1 + 0.005 * x; peak = max(peak, bal); mdd = max(mdd, 1 - bal / peak); y = datetime.fromtimestamp(t['cl'], UTC).year; yrs[y] = bal
        prev = 100000.0; ypct = {}
        for y in sorted(yrs): ypct[y] = round(100 * (yrs[y] / prev - 1), 1); prev = yrs[y]
        dl = {}
        for t, x in zip(v, r): d = datetime.fromtimestamp(t['cl'], UTC).date(); dl[d] = dl.get(d, 0) + x
        out[f'{feed} {lab}'] = dict(trades=len(r), R=round(float(e[-1]), 1), ddR=round(dd, 1), worst_day_R=round(min(dl.values()), 2), fixed_return_pct=round(float(e[-1]) * 0.5, 1),
                                    fixed_dd_pct=round(dd * 0.5, 1), comp_end=round(bal), comp_return_pct=round(100 * (bal / 1e5 - 1), 1), comp_dd_pct=round(100 * mdd, 1), comp_years_pct=ypct)
        print(f'{feed} {lab}', out[f'{feed} {lab}'])
(H / 'MIXED_USDJPY_RISK.json').write_text(json.dumps(out, indent=1, default=str))
