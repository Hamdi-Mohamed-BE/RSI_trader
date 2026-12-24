"""Staged search (PLAN.md) for track A (plain box) and B (15m trend fixed ON). python search.py -> SEARCH.json"""
import itertools, json, time
from datetime import date
import numpy as np
from engine import load, run_many, RAW, H
E = load(); DAYS = np.array([date.fromisoformat(x) for x in E['days']])
W = dict(dev=(date(2020, 1, 1), date(2023, 12, 19)), val=(date(2023, 12, 19), date(2024, 12, 19)), oos=(date(2024, 12, 19), date(2026, 12, 19)), all=(date(2020, 1, 1), date(2026, 12, 19)))
MASK = {k: (DAYS >= a) & (DAYS < b) for k, (a, b) in W.items()}
MONTHS = {k: (b - a).days / 30.4375 for k, (a, b) in W.items()}
DIMS = {   # name: (indices in the config vector, values)
    'box': ((0, 15), [(60, 0), (90, 1), (120, 2), (135, 3)]),
    'tf': ((1,), [(1,), (5,), (15,)]),
    'entry': ((2,), [(0,), (1,), (2,)]),
    'last': ((3,), [(180,), (210,), (240,), (300,)]),
    'stop': ((4, 5), [(0, 0), (1, 0), (2, 2), (2, 4), (2, 6)]),
    'target': ((6,), [(0.5,), (1,), (1.5,), (2,), (3,), (4,), (6,), (0,)]),
    'mgmt': ((7, 8, 9), [(0, 0, 0), (1, 0, 0), (2, 2, 1), (2, 4, 1), (2, 3, 0.5)]),
    'exit': ((10,), [(300,), (420,), (540,)]),
    'dir': ((11,), [(0,), (1,), (2,)]),
    'filter': ((13,), [(f,) for f in range(10)]),
    'trades': ((14,), [(1,), (2,)]),
}


def make(base, **kv):
    c = base.copy()
    for d, v in kv.items():
        for ix, val in zip(DIMS[d][0], v): c[ix] = val
    return c


def key(c): return tuple(float(x) for x in c)


def metrics(Rc, w):
    x = Rc[MASK[w]].ravel(); x = x[~np.isnan(x)]
    if len(x) == 0: return dict(trades=0, R=0.0, PF=0.0, rdd=0.0, per_month=0.0, win=0.0, dd=0.0)
    eq = np.cumsum(x); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()); pos = x[x > 0].sum(); neg = -x[x < 0].sum()
    return dict(trades=int(len(x)), per_month=round(len(x) / MONTHS[w], 2), per_day=round(len(x) / (MONTHS[w] * 30.4375 * 5 / 7), 2), R=round(float(x.sum()), 2),
                PF=round(float(pos / neg), 3) if neg > 0 else 99.0, win=round(100 * float((x > 0).mean()), 1), dd=round(dd, 2), rdd=round(float(x.sum()) / dd, 3) if dd > 0 else 99.0)


CACHE = {}


def evaluate(cfgs):
    new = [c for c in cfgs if key(c) not in CACHE]
    for s in range(0, len(new), 512):
        part = np.array(new[s:s + 512]); R, _ = run_many(E['G'], E['F'], E['early'], E['dow'], E['dtr'], E['vol'], E['gap'], E['boxr'], E['boxm'], part)
        for c, r in zip(part, R): CACHE[key(c)] = dict(R=r, dev=metrics(r, 'dev'))
    return [CACHE[key(c)] for c in cfgs]


def score(keys):
    el = [k for k in keys if CACHE[k]['dev']['per_month'] >= 5 and CACHE[k]['dev']['PF'] >= 1.10]
    if not el: return {}
    pf = sorted(el, key=lambda k: -CACHE[k]['dev']['PF']); rd = sorted(el, key=lambda k: -CACHE[k]['dev']['rdd'])
    return {k: (pf.index(k) + rd.index(k)) / 2 for k in el}


def neighbours(c):
    out = []
    for d, (ix, vals) in DIMS.items():
        cur = tuple(c[i] for i in ix)
        if cur not in [tuple(float(x) for x in v) for v in vals]: continue
        j = [tuple(float(x) for x in v) for v in vals].index(cur)
        for q in (j - 1, j + 1):
            if 0 <= q < len(vals): out.append(make(c, **{d: vals[q]}))
    return out


def track(name, base):
    t0 = time.time(); s1 = [base] + [make(base, **{d: v}) for d, (_, vals) in DIMS.items() for v in vals]
    evaluate(s1); top = {}
    for d, (_, vals) in DIMS.items():
        cs = [make(base, **{d: v}) for v in vals]; sc = score([key(c) for c in cs])
        order = sorted(range(len(vals)), key=lambda q: sc.get(key(cs[q]), 1e9))
        top[d] = [vals[q] for q in order[:2]]
    s2 = [make(base, **dict(zip(DIMS, combo))) for combo in itertools.product(*[top[d] for d in DIMS])]
    evaluate(s2); allk = list(dict.fromkeys([key(c) for c in s1 + s2])); sc = score(allk)
    fin = sorted(sc, key=lambda k: sc[k])[:3]; res = []
    for k in fin:
        c = np.array(k); nb = neighbours(c); ev = evaluate(nb)
        prof = sum(1 for e in ev if e['dev']['R'] > 0) / len(ev); med = float(np.median([e['dev']['PF'] for e in ev]))
        R = CACHE[k]['R']; res.append(dict(cfg=list(k), dev=CACHE[k]['dev'], val=metrics(R, 'val'), plateau_profitable=round(100 * prof, 1), plateau_median_pf=round(med, 3),
                                           plateau_pass=prof >= 0.70 and med >= 1.05, neighbours=len(ev)))
    rawR = CACHE[key(base)]['R']; raw = {w: metrics(rawR, w) for w in W}
    ok = [f for f in res if f['plateau_pass'] and f['val']['R'] > 0 and f['val']['PF'] >= 1.10 and f['val']['rdd'] > raw['val']['rdd']]
    pick = max(ok, key=lambda f: f['val']['rdd']) if ok else None
    out = dict(stage1=len(s1), stage2=len(s2), top_values={d: [list(v) for v in top[d]] for d in top}, finalists=res, raw=raw,
               verdict='PICK' if pick else 'NO_IMPROVEMENT_AT_VALIDATION', pick=pick['cfg'] if pick else None, configs_evaluated=len(CACHE))
    if pick:
        out['pick_windows'] = {w: metrics(CACHE[key(np.array(pick['cfg']))]['R'], w) for w in W}
    out['stage1_table'] = [dict(cfg=list(key(c)), dev=CACHE[key(c)]['dev']) for c in s1]
    print(name, 'stage1', len(s1), 'stage2', len(s2), 'evaluated', len(CACHE), round(time.time() - t0), 's', flush=True)
    for f in res: print('  finalist', f['cfg'], 'dev', f['dev'], 'val', f['val'], 'plateau', f['plateau_profitable'], f['plateau_median_pf'], flush=True)
    print('  raw val', raw['val'], '->', out['verdict'], flush=True); return out


if __name__ == '__main__':
    A = track('A', RAW.copy()); bB = RAW.copy(); bB[12] = 1; B = track('B', bB)
    (H / 'SEARCH.json').write_text(json.dumps(dict(A=A, B=B, total_configs=len(CACHE)), indent=1), encoding='utf-8')
    np.savez_compressed(H / 'ledgers.npz', keys=np.array(list(CACHE.keys())), R=np.array([v['R'] for v in CACHE.values()]))
