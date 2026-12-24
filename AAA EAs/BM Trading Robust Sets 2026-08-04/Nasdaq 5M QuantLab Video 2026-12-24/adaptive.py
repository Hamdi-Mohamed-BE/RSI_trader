"""ADDENDUM 1 replay. -> ADAPTIVE.json"""
import importlib.util, json, statistics
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD); BD.H = H
ep = lambda d: datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()  # noqa: E731
W = dict(all=('2020-01-01', '2026-12-19'), dev=('2020-01-01', '2023-12-19'), val=('2023-12-19', '2024-12-19'), oos=('2024-12-19', '2026-12-19'), last12m=('2025-12-19', '2026-12-19'), y2023=('2023-01-01', '2024-01-01'))


def ledger(k):
    P = BD.positions(k); v = [BD.ppl(p) for p in P]; med = statistics.median([x for x in v if x and x > 0]); out = []
    for p, x in zip(P, v):
        if p['sl'] <= 0: continue
        x = x if x and x > 0 and abs(x / med - 1) < 0.5 else med; dist = abs(p['fill'] - p['sl'])
        out.append((p['op'], max(e[0] for e in p['exits']), (p['gross'] + p['com'] + p['swap'] - 0.625 * p['vol']) / (dist * x * p['vol']), dist))
    return sorted(out)


def factors(L, mode):
    f = []
    for i, q in enumerate(L):
        if i < 60: f.append(1.0); continue
        m = float(np.median([z[3] for z in L[i - 60:i]])); r = q[3] / m if mode == 'ADAPT' else m / q[3]; f.append(min(2.0, max(0.5, r)))
    return np.array(f)


def st(L, f, a, b):
    idx = [i for i, q in enumerate(L) if ep(a) <= q[0] < ep(b)]
    if not idx: return {}
    v = np.array([L[i][2] * f[i] for i in idx]); eq = np.cumsum(v); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max())
    mo = (ep(b) - ep(a)) / 86400 / 30.4375
    return dict(trades=len(v), per_month=round(len(v) / mo, 1), per_day=round(len(v) / mo / 21.74, 2), R=round(float(v.sum()), 1), pct=round(float(v.sum()) * 0.5, 1),
                PF=round(float(v[v > 0].sum() / -v[v < 0].sum()), 2), dd=round(dd, 1), r_dd=round(float(v.sum()) / dd, 2) if dd else None, mean_f=round(float(f[idx].mean()), 2))


out = {}
for k in ('CUR', 'CUR_DIOFF', 'VT', 'VC', 'VT_DION', 'VC_DION', 'CUR@dkm1', 'VT@dkm1', 'VC@dkm1'):
    if not (H / 'native' / k).exists(): continue
    L = ledger(k); out[k] = {}
    for mode in ('FIXED', 'ADAPT', 'INV'):
        f = np.ones(len(L)) if mode == 'FIXED' else factors(L, mode)
        out[k][mode] = {w: st(L, f, *ab) for w, ab in W.items()}; out[k][mode]['max_f_share'] = round(float((f >= 1.999).mean() * 100), 1); out[k][mode]['min_f_share'] = round(float((f <= 0.501).mean() * 100), 1)
        a = out[k][mode]
        print(f"{k:10s} {mode:5s} R {a['all']['R']:7.1f} ({a['all']['pct']}%) PF {a['all']['PF']} DD {a['all']['dd']} R/DD {a['all']['r_dd']} meanf {a['all']['mean_f']} at2x {a['max_f_share']}% at0.5 {a['min_f_share']}% | dev {a['dev']['R']} ({a['dev']['r_dd']}) val {a['val']['R']} ({a['val']['r_dd']}) oos {a['oos']['R']} ({a['oos']['r_dd']}) 12m {a['last12m']['R']} 2023 {a['y2023']['R']}")
(H / 'ADAPTIVE.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
