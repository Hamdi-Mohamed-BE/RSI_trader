"""Staged search per PLAN.md (DAX box). python search.py -> SEARCH.json, ledgers.npz"""
import itertools, json, time
from datetime import date
import numpy as np
from engine import load, run, RAW, H
E = load(); DAYS = np.array([date.fromisoformat(x) for x in E['days']])
W = dict(dev=(date(2020, 1, 1), date(2023, 12, 19)), val=(date(2023, 12, 19), date(2024, 12, 19)), oos=(date(2024, 12, 19), date(2026, 12, 19)), all=(date(2020, 1, 1), date(2026, 12, 19)),
         last12m=(date(2025, 12, 19), date(2026, 12, 19)))
W.update({str(y): (date(y, 1, 1), date(y + 1, 1, 1) if y < 2026 else date(2026, 12, 19)) for y in range(2020, 2027)})
MASK = {k: (DAYS >= a) & (DAYS < b) for k, (a, b) in W.items()}; MONTHS = {k: (b - a).days / 30.4375 for k, (a, b) in W.items()}
DIMS = {'bstart': ((0,), [(480,), (540,), (570,)]), 'blen': ((1,), [(15,), (30,), (60,), (90,), (120,)]), 'sig': ((2,), [(0,), (1,), (2,)]),
        'stime': ((3,), [(630,), (660,), (690,), (720,), (780,), (840,)]), 'trend': ((4,), [(0,), (1,), (2,), (3,)]), 'skip': ((5,), [(-1,), (0,), (1,), (2,), (3,), (4,)]),
        'stop': ((6, 7), [(0, 1), (0, 2), (0, 3), (0, 5), (0, 7), (1, 0), (2, 0)]), 'target': ((8,), [(0,), (1,), (1.5,), (2,), (3,), (4,), (6,)]),
        'mgmt': ((9, 10, 11), [(0, 0, 0), (1, 0.5, 0), (1, 1, 0), (2, 0.5, 1), (2, 0.5, 2), (2, 0.5, 3), (2, 1, 1), (2, 1, 2), (2, 1, 3)]),
        'exit': ((12,), [(780,), (900,), (960,), (1020,), (1050,), (1200,)]), 'dir': ((13,), [(0,), (1,), (2,)])}


def make(base, **kv):
    c = list(base)
    for d, v in kv.items():
        for ix, val in zip(DIMS[d][0], v): c[ix] = float(val)
    return c


key = lambda c: tuple(float(x) for x in c)  # noqa: E731


def metrics(Rc, w):
    x = Rc[MASK[w]].ravel(); x = x[~np.isnan(x)]
    if len(x) == 0: return dict(trades=0, per_month=0, per_day=0, R=0.0, PF=0.0, win=0.0, dd=0.0, rdd=0.0)
    eq = np.cumsum(x); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()); pos = x[x > 0].sum(); neg = -x[x < 0].sum()
    return dict(trades=int(len(x)), per_month=round(len(x) / MONTHS[w], 2), per_day=round(len(x) / MONTHS[w] / 21.74, 2), R=round(float(x.sum()), 2),
                PF=round(float(pos / neg), 3) if neg > 0 else 99.0, win=round(100 * float((x > 0).mean()), 1), dd=round(dd, 2), rdd=round(float(x.sum()) / dd, 3) if dd > 0 else 99.0)


CACHE = {}


def evaluate(cfgs):
    new = list(dict.fromkeys(key(c) for c in cfgs if key(c) not in CACHE))
    for s in range(0, len(new), 1024):
        R = run(E, new[s:s + 1024])
        for c, r in zip(new[s:s + 1024], R): CACHE[c] = dict(R=r, dev=metrics(r, 'dev'))
    return [CACHE[key(c)] for c in cfgs]


def score(keys):
    el = [k for k in keys if CACHE[k]['dev']['per_month'] >= 2 and CACHE[k]['dev']['PF'] >= 1.10]
    pf = sorted(el, key=lambda k: -CACHE[k]['dev']['PF']); rd = sorted(el, key=lambda k: -CACHE[k]['dev']['rdd'])
    return {k: (pf.index(k) + rd.index(k)) / 2 for k in el}


def neighbours(c):
    out = []
    for d, (ix, vals) in DIMS.items():
        vv = [tuple(float(x) for x in v) for v in vals]; cur = tuple(c[i] for i in ix)
        if cur not in vv: continue
        j = vv.index(cur)
        for q in (j - 1, j + 1):
            if 0 <= q < len(vals): out.append(make(c, **{d: vals[q]}))
    return out


if __name__ == '__main__':
    t0 = time.time(); base = list(RAW)
    s1 = [base] + [make(base, **{d: v}) for d, (_, vals) in DIMS.items() for v in vals]; evaluate(s1); top = {}
    for d, (_, vals) in DIMS.items():
        cs = [make(base, **{d: v}) for v in vals]; sc = score([key(c) for c in cs])
        order = sorted(range(len(vals)), key=lambda q: sc.get(key(cs[q]), 1e9 + q)); top[d] = [vals[q] for q in order[:2]]
    s2 = [make(base, **dict(zip(DIMS, combo))) for combo in itertools.product(*[top[d] for d in DIMS])]; evaluate(s2)
    allk = list(dict.fromkeys(key(c) for c in s1 + s2)); sc = score(allk); fin = sorted(sc, key=lambda k: sc[k])[:3]; res = []
    for k in fin:
        ev = evaluate(neighbours(list(k))); prof = sum(e['dev']['R'] > 0 for e in ev) / len(ev); med = float(np.median([e['dev']['PF'] for e in ev]))
        res.append(dict(cfg=list(k), dev=CACHE[k]['dev'], val=metrics(CACHE[k]['R'], 'val'), plateau_profitable=round(100 * prof, 1), plateau_median_pf=round(med, 3), plateau_pass=prof >= 0.7 and med >= 1.05))
    raw = {w: metrics(CACHE[key(base)]['R'], w) for w in W}
    ok = [f for f in res if f['plateau_pass'] and f['val']['R'] > 0 and f['val']['PF'] >= 1.10 and f['val']['rdd'] > raw['val']['rdd']]
    pick = max(ok, key=lambda f: f['val']['rdd']) if ok else None
    out = dict(stage1=len(s1), stage2=len(s2), configs=len(CACHE), top_values={d: [list(v) for v in top[d]] for d in top}, finalists=res, raw=raw,
               verdict='PICK' if pick else 'NO_IMPROVEMENT_AT_VALIDATION', pick=pick['cfg'] if pick else None,
               stage1_table=[dict(cfg=list(key(c)), dev=CACHE[key(c)]['dev']) for c in s1])
    (H / 'SEARCH.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    np.savez_compressed(H / 'ledgers.npz', keys=np.array(list(CACHE.keys())), R=np.array([v['R'] for v in CACHE.values()]))
    print('stage1', len(s1), 'stage2', len(s2), 'configs', len(CACHE), round(time.time() - t0), 's'); print('top', out['top_values'])
    for f in res: print('finalist', f['cfg'], '\n   dev', f['dev'], '\n   val', f['val'], '| plateau', f['plateau_profitable'], f['plateau_median_pf'])
    print('raw dev', raw['dev'], '\nraw val', raw['val'], '->', out['verdict'], out['pick'])
