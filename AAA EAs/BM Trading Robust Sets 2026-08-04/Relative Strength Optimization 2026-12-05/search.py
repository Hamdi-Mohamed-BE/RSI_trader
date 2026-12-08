"""Stage 5 staged search (PLAN.md). uv run --with numba --with numpy python search.py search | finalize
search  : stages 1-10 on DEVELOPMENT only, top 3 carried, every config -> SEARCH_RESULTS.json
finalize: plateau check, walk-forward (pre-OOS), validation pick, then OOS once -> FINAL.json"""
import json, sys, time
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline'))
import engine as E  # noqa: E402
import robustness  # noqa: E402
COMM = 0.625
DEV = ('2019-07-16', '2023-11-28'); VAL = ('2023-11-28', '2024-11-28'); OOS = ('2024-11-28', '2026-11-28'); ALL = ('2019-07-16', '2026-11-28')
BASE = dict(E.DEFAULT); BASE['target'] = round(1.0 / 0.6, 4)
ORDERED = dict(check=[15, 30, 45, 60, 90], z=[0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5], lookback=[10, 20, 40, 60], stop=[0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.25],
               be=[0.0, 0.5, 1.0], trail=[0.0, 0.25, 0.5, 0.75], trail_start=[0.5, 1.0, 1.5],
               target=[0.0, 0.5, 0.75, 1.0, 1.25, 1.5, round(1.0 / 0.6, 4), 2.0, 2.5, 3.0, 4.0, 5.0, 6.0], flat=['12:00', '14:00', '15:58'], recheck=['none', '11:00', '12:00'])
D = None


def data():
    global D
    if D is None: D = E.Data(COMM)
    return D


def key(c): return json.dumps({k: c[k] for k in sorted(c)}, sort_keys=True)


_LEDGER = {}


def ledger(c):
    """list of (date, epoch, r)."""
    k = key(c)
    if k not in _LEDGER:
        d = data(); tr = E.run(d, c); _LEDGER[k] = [(d.DATE[int(r[0])], int(d.t[int(r[4])]), float(r[3])) for r in tr]
    return _LEDGER[k]


def stats(rows, w):
    x = [r[2] for r in rows if w[0] <= r[0] < w[1]]
    m = (datetime.fromisoformat(w[1]) - datetime.fromisoformat(w[0])).days / 30.4375
    if not x: return dict(n=0, per_month=0.0, per_day=0.0, R=0.0, PF=None, DD=None, RDD=None, win=None, avgR=None)
    g = sum(v for v in x if v > 0); l = -sum(v for v in x if v < 0); eq = pk = dd = 0.0
    for v in x: eq += v; pk = max(pk, eq); dd = max(dd, pk - eq)
    return dict(n=len(x), per_month=round(len(x) / m, 1), per_day=round(len(x) / (m * 21.0), 2), R=round(sum(x), 2), PF=round(g / l, 3) if l else None, DD=round(dd, 2),
                RDD=round(sum(x) / max(dd, 1.0), 3), win=round(100 * sum(v > 0 for v in x) / len(x), 1), avgR=round(sum(x) / len(x), 4))


def dev_eval(c):
    a = stats(ledger(c), DEV); a['eligible'] = a['n'] >= 250; return a


TRIED = {}


def evaluate(cands, stage):
    out = []
    for c in cands:
        k = key(c)
        if k not in TRIED: TRIED[k] = dict(cfg=c, stage=stage, dev=dev_eval(c))
        out.append(TRIED[k])
    return out


def top3(results):
    el = [r for r in results if r['dev']['eligible'] and r['dev']['PF'] is not None]
    if not el: return []
    pf = sorted(el, key=lambda r: -r['dev']['PF']); rd = sorted(el, key=lambda r: -r['dev']['RDD'])
    rank = {key(r['cfg']): (pf.index(r) + rd.index(r)) / 2 for r in el}
    uniq = []; seen = set()
    for r in sorted(el, key=lambda r: (rank[key(r['cfg'])], -r['dev']['PF'])):
        if key(r['cfg']) in seen: continue
        seen.add(key(r['cfg'])); uniq.append(r)
    return uniq[:3]


def search():
    t0 = time.time(); log = {}
    stages = [
        ('1 check time', lambda c: [dict(check=v) for v in ORDERED['check']]),
        ('2 signal', lambda c: [dict(z=z, beta=b) for z in ORDERED['z'] for b in ('ols', 'one')]),
        ('3 lookback', lambda c: [dict(lookback=v) for v in ORDERED['lookback']]),
        ('4 initial stop', lambda c: [dict(stop=v) for v in ORDERED['stop']]),
        ('5 stop management', lambda c: [dict(trail=0.0, be=0.0)] + [dict(trail=0.0, be=v) for v in (0.5, 1.0)] +
                                        [dict(trail=t, trail_start=s, be=0.0) for t in (0.25, 0.5, 0.75) for s in ORDERED['trail_start']]),
        ('6 target', lambda c: [dict(target=v) for v in ORDERED['target']]),
        ('7 session', lambda c: [dict(flat=f, recheck=r) for f in ORDERED['flat'] for r in ORDERED['recheck']
                                 if not (r == '12:00' and f == '12:00') and not (r != 'none' and c['check'] > 60)]),
        ('8 direction', lambda c: [dict(direction=v) for v in ('both', 'long', 'short')]),
        ('9 filters', lambda c: [dict(trend=0, vol=0, dow='none', agree=False), dict(trend=1), dict(trend=-1), dict(vol=1), dict(vol=-1), dict(dow='mon'), dict(dow='fri'), dict(agree=True)]),
        ('10 management', lambda c: [dict(max_trades=v) for v in (1, 2)]),
    ]
    carry = [dict(BASE)]; evaluate(carry, '0 raw MAIN')
    for name, grid in stages:
        cands = [dict(c, **g) for c in carry for g in grid(c)]
        res = evaluate(cands, name); best = top3(res)
        if not best: print('NO ELIGIBLE at', name); break
        carry = [b['cfg'] for b in best]
        log[name] = [dict(cfg=b['cfg'], dev=b['dev']) for b in best]
        print(f"{name:18s} tried {len(res):3d} | " + ' | '.join(f"PF {b['dev']['PF']} R {b['dev']['R']} DD {b['dev']['DD']} n {b['dev']['n']}" for b in best), f"({time.time() - t0:.0f}s)", flush=True)
    json.dump(dict(configs_tried=len(TRIED), stages=log, all=list(TRIED.values())), open(H / 'SEARCH_RESULTS.json', 'w'), indent=1)
    print('CONFIGS TRIED', len(TRIED))


def neighbours(c):
    out = []
    for dim, vals in ORDERED.items():
        if c.get(dim) not in vals: continue
        if dim == 'trail_start' and c['trail'] == 0: continue
        i = vals.index(c[dim])
        for j in (i - 1, i + 1):
            if 0 <= j < len(vals): out.append(dict(c, **{dim: vals[j]}))
    out.append(dict(c, beta={'ols': 'one', 'one': 'ols'}[c['beta']]))
    out.append(dict(c, max_trades={1: 2, 2: 1}[c['max_trades']]))
    out = [n for n in out if not (n['recheck'] == '12:00' and n['flat'] == '12:00') and not (n['recheck'] != 'none' and n['check'] > 60)]
    return [n for n in out if key(n) != key(c)]


def finalize():
    S = json.load(open(H / 'SEARCH_RESULTS.json')); last = list(S['stages'])[-1]; fin = [x['cfg'] for x in S['stages'][last]]
    for r in S['all']: TRIED[key(r['cfg'])] = r
    out = dict(configs_tried_search=S['configs_tried'], finalists=[])
    for c in fin:
        nb = neighbours(c); ev = evaluate(nb, 'plateau'); prof = [e for e in ev if e['dev']['R'] > 0]
        pfs = sorted(e['dev']['PF'] or 0 for e in ev); med = pfs[len(pfs) // 2] if pfs else 0
        ok = len(prof) / max(1, len(ev)) >= 0.70 and med >= 1.05
        out['finalists'].append(dict(cfg=c, dev=dev_eval(c), plateau=dict(neighbours=len(ev), profitable_pct=round(100 * len(prof) / max(1, len(ev)), 1), median_pf=med, PASS=ok,
                                                                           worst=[dict(changed={k: e['cfg'][k] for k in e['cfg'] if e['cfg'][k] != c[k]}, R=e['dev']['R'], PF=e['dev']['PF']) for e in sorted(ev, key=lambda e: e['dev']['R'])[:4]])))
    t0 = int(datetime(2019, 7, 16, tzinfo=timezone.utc).timestamp()); t1 = int(datetime(2024, 11, 28, tzinfo=timezone.utc).timestamp())
    led = {key(r['cfg']): [(e, rr) for d, e, rr in ledger(r['cfg']) if t0 <= e < t1] for r in TRIED.values()}
    nbm = {key(r['cfg']): [key(n) for n in neighbours(r['cfg']) if key(n) in led] for r in TRIED.values()}
    wf = robustness.walk_forward(led, nbm, robustness.rolling_folds(t0, t1), min_trades=30, blind_runs=2000)
    for f in wf['folds']: f['choice'] = json.loads(f['choice']) if f['choice'] else None
    out['walk_forward'] = wf
    raw = ledger(BASE); out['raw_MAIN'] = {w: stats(raw, v) for w, v in dict(dev=DEV, val=VAL, oos=OOS, all=ALL).items()}
    for f in out['finalists']: f['val'] = stats(ledger(f['cfg']), VAL)
    ok = [f for f in out['finalists'] if f['plateau']['PASS'] and f['val']['R'] > 0 and (f['val']['PF'] or 0) >= 1.10]
    out['configs_tried_total'] = len(TRIED)
    if not ok:
        out['verdict'] = 'REJECTED_AT_VALIDATION'; out['pick'] = None
    else:
        pick = max(ok, key=lambda f: f['val']['RDD']); out['pick'] = pick['cfg']
        if pick['val']['RDD'] <= out['raw_MAIN']['val']['RDD']:
            out['verdict'] = 'NO_IMPROVEMENT_AT_VALIDATION'
        else:
            o = stats(ledger(pick['cfg']), OOS); out['oos'] = o
            out['verdict'] = 'OOS_PASS' if o['R'] > 0 and (o['PF'] or 0) >= 1.10 else 'REJECTED_AT_OOS'
    json.dump(out, open(H / 'FINAL.json', 'w'), indent=1, default=str)
    print(json.dumps({k: v for k, v in out.items() if k != 'walk_forward'}, indent=1, default=str)[:7000]); print('WF', json.dumps(wf['chained']), json.dumps(wf['blind']), wf['verdict'])


if __name__ == '__main__':
    {'search': search, 'finalize': finalize}[sys.argv[1]]()
