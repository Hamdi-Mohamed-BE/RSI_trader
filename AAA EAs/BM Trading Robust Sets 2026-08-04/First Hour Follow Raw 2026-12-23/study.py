import json, sys, datetime, statistics
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline')); import robustness as R
SRC = {'USTEC': (B / 'Best 1-Step Since 2019 2026-12-15/bars/USTEC_m1.npy', 1.5), 'US500': (B / 'Index IBS Frequency Raw 2026-12-03/bars/US500_m1.npy', 0.5),
       'US30': (B / 'Index IBS Frequency Raw 2026-12-03/bars/US30_m1.npy', 2.0)}
def off(y):
    def ns(m, n): f = datetime.date(y, m, 1); return 1 + (6 - f.weekday()) % 7 + (n - 1) * 7
    return (datetime.datetime(y, 3, ns(3, 2), 7, tzinfo=datetime.timezone.utc).timestamp(), datetime.datetime(y, 11, ns(11, 1), 6, tzinfo=datetime.timezone.utc).timestamp())
W = dict(all=('2020-01-01', '2026-12-31'), dev=('2020-01-01', '2023-12-05'), val=('2023-12-05', '2024-12-05'), oos=('2024-12-05', '2026-12-31'), last12m=('2025-12-05', '2026-12-31'))
def ep(s): return datetime.datetime.fromisoformat(s).replace(tzinfo=datetime.timezone.utc).timestamp()
def st(rows, a, b):
    r = [x['r'] for x in rows if ep(a) <= x['t'] < ep(b)]; n = len(r)
    if not n: return dict(trades=0)
    m = (min(ep(b), rows[-1]['t']) - ep(a)) / 86400 / 30.4375; gw = sum(v for v in r if v > 0); gl = -sum(v for v in r if v < 0)
    return dict(trades=n, per_month=round(n / m, 1), per_day=round(n / (m * 21.74), 2), r=round(sum(r), 1), pf=round(gw / gl, 2) if gl else None, win=round(100 * sum(v > 0 for v in r) / n, 1), dd_r=round(R.max_drawdown(r), 1))
out = {}
for sym, (p, floor) in SRC.items():
    x = np.load(p); x = x[x[:, 0] >= ep('2020-01-01') - 86400]; t = x[:, 0].astype(np.int64)
    yrs = {}; o = np.empty(len(t))
    for i, v in enumerate(t):
        y = datetime.datetime.fromtimestamp(int(v), datetime.timezone.utc).year
        if y not in yrs: yrs[y] = off(y)
        a, b = yrs[y]; o[i] = -4 if a <= v < b else -5
    ny = t + (o * 3600).astype(np.int64); mn = (ny % 86400) // 60; dd = ny // 86400
    sp = x[:, 6] * (0.01 if sym != 'US30' else 0.01)
    rows = {'FOLLOW': [], 'FADE': []}; fh, rest = [], []
    for d in np.unique(dd):
        m = np.flatnonzero((dd == d) & (mn >= 570) & (mn < 960))
        if len(m) < 380: continue
        mm = mn[m]; i0 = m[0]; i1 = m[mm >= 629][0] if (mm >= 629).any() else None; i2 = m[mm >= 630][0] if (mm >= 630).any() else None; i3 = m[mm >= 955][0] if (mm >= 955).any() else None
        if None in (i1, i2, i3): continue
        f = x[i1, 4] - x[i0, 1]; s = 1 if f > 0 else -1 if f < 0 else 0
        if s == 0: continue
        ent, ex = x[i2, 1], x[i3, 1]; cost = max(sp[i2], floor); unit = ent * 0.01
        fh.append(f / x[i0, 1]); rest.append((ex - ent) / ent)
        rows['FOLLOW'].append(dict(t=float(t[i2]), r=(s * (ex - ent) - cost) / unit)); rows['FADE'].append(dict(t=float(t[i2]), r=(-s * (ex - ent) - cost) / unit))
    c = float(np.corrcoef(fh, rest)[0, 1])
    out[sym] = dict(corr_first_hour_vs_rest=round(c, 4), days=len(fh))
    for k, rr in rows.items():
        mc = R.three_monte_carlo([z['r'] for z in rr], runs=1000)
        out[sym][k] = dict({w: st(rr, *v) for w, v in W.items()}, years={y: st(rr, f'{y}-01-01', f'{y + 1}-01-01').get('r') for y in range(2020, 2027)}, mc_resample=mc['resample']['red_pct'])
    print(sym, 'corr', round(c, 4), 'days', len(fh)); [print(' ', k, out[sym][k]['all'], out[sym][k]['years'], 'oos', out[sym][k]['oos'].get('r'), 'mc', out[sym][k]['mc_resample']) for k in rows]
(H / 'RESULTS.json').write_text(json.dumps(out, indent=1))
