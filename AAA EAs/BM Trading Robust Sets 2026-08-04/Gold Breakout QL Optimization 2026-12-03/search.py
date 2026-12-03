"""Stage 5 search (PLAN.md). Run from AAA EAs/EA store: uv run --with numba --with pandas python "<this>" search | oos
search: staged development search -> plateau -> validation pick -> walk-forward (no OOS numbers are computed or stored).
oos:    the frozen pick (FINAL.json) and raw MAIN on OOS, run once."""
import json, sys, time
from pathlib import Path
import numpy as np
import engine as E
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / 'Calyx Research Pipeline'))
import robustness  # noqa: E402

H = Path(__file__).resolve().parent
DEV = ('2019-01-01', '2023-11-28'); VAL = ('2023-11-28', '2024-11-28'); OOS = ('2024-11-28', '2026-11-28'); PRE = ('2019-01-01', '2024-11-28')
DIMS = {
    'tf': ['M5', 'M15', 'M30', 'H1'],
    'entry': ['stop', 'close'],
    'chan_h': [12, 24, 48, 72, 105, 150, 210],
    'dir_h': [0, 12, 24, 36, 72, 144],
    'stop': [1.0, 1.5, 2.0, 2.5, 3.0, 3.9, 5.0],
    'mgmt': E.MGMT,
    'target': [0, 0.5, 0.75, 1.0, 4.2 / 3.9, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0],
    'sess': ['asia', 'london', 'ny', 'ldn_ny', '07-20', '01-20'],
    'flat': [True, False],
    'side': ['both', 'long', 'short'],
    'filt': E.FILTERS,
    'maxday': [1, 2, 3, 0],
}
STAGES = [['tf'], ['entry'], ['chan_h'], ['dir_h'], ['stop'], ['mgmt'], ['target'], ['sess', 'flat'], ['side'], ['filt'], ['maxday']]
MIN_DEV = 300
key = lambda c: json.dumps({k: c[k] for k in DIMS}, sort_keys=True)


class Book:
    def __init__(self):
        self.D = E.Data(); self.res = {}; self.ledgers = {}

    def eval(self, c):
        k = key(c)
        if k not in self.res:
            tr = E.run(self.D, c, PRE[0], PRE[1])   # pre-OOS only: OOS trades are never produced during the search
            self.res[k] = dict(cfg={d: c[d] for d in DIMS}, dev=E.stats(tr, *DEV), val=E.stats(tr, *VAL))
            m = tr['op'] < E.ep(PRE[1]); self.ledgers[k] = [(int(o), float(r)) for o, r in zip(tr['op'][m], tr['r'][m])]
        return self.res[k]


def rank(rows):
    ok = [r for r in rows if r['dev']['trades'] >= MIN_DEV and r['dev']['total_r'] > 0 and r['dev']['pf']]
    if not ok: return []
    pf = sorted(ok, key=lambda r: -r['dev']['pf']); rd = sorted(ok, key=lambda r: -(r['dev']['ret_dd'] or 0))
    sc = {key(r['cfg']): (pf.index(r) + rd.index(r)) / 2 for r in ok}
    return sorted(ok, key=lambda r: (sc[key(r['cfg'])], -r['dev']['pf']))


def neighbours(c):
    out = []
    for d, vals in DIMS.items():
        i = vals.index(c[d]) if c[d] in vals else None
        if i is None: continue
        for j in (i - 1, i + 1):
            if 0 <= j < len(vals): out.append(dict(c, **{d: vals[j]}))
    return out


def search():
    t0 = time.time(); B = Book(); raw = dict(E.RAW); log = []
    carried = [raw]
    for st in STAGES:
        pool = []
        for base in carried:
            grids = [[]]
            for d in st: grids = [g + [(d, v)] for g in grids for v in DIMS[d]]
            for g in grids: pool.append(B.eval(dict(base, **dict(g))))
        uniq = {key(r['cfg']): r for r in pool}; ranked = rank(list(uniq.values()))
        carried = [dict(r['cfg']) for r in ranked[:3]]
        log.append(dict(stage='+'.join(st), evaluated=len(uniq), top3=[dict(cfg=r['cfg'], dev=r['dev']) for r in ranked[:3]],
                        table=[dict(cfg={d: r['cfg'][d] for d in st}, base=key({k: v for k, v in r['cfg'].items()}), dev=r['dev']) for r in uniq.values()]))
        print(st, len(uniq), [(r['dev']['pf'], r['dev']['ret_dd'], r['dev']['trades']) for r in ranked[:3]], round(time.time() - t0), flush=True)
    finalists = carried
    plat = []
    for c in finalists:
        nb = [B.eval(n) for n in neighbours(c)]; prof = [n for n in nb if n['dev']['total_r'] > 0]
        pfs = sorted((n['dev']['pf'] or 0) for n in nb); med = pfs[len(pfs) // 2] if pfs else 0
        plat.append(dict(cfg=c, dev=B.eval(c)['dev'], neighbours=len(nb), profitable_pct=round(100 * len(prof) / len(nb), 1), median_pf=med,
                         passes=len(prof) / len(nb) >= 0.70 and med >= 1.05))
        print('plateau', plat[-1]['profitable_pct'], med, flush=True)
    cands = [dict(p, val=B.eval(p['cfg'])['val']) for p in plat if p['passes']]
    ok = [c for c in cands if c['val']['total_r'] > 0 and (c['val']['pf'] or 0) >= 1.10]
    pick = max(ok, key=lambda c: c['val']['ret_dd'] or 0) if ok else None
    # walk-forward over every evaluated configuration (pre-OOS)
    keys = list(B.ledgers); nbk = {k: [key(n) for n in neighbours(json.loads(k)) if key(n) in B.ledgers] for k in keys}
    folds = robustness.rolling_folds(E.ep(PRE[0]), E.ep(PRE[1]))
    wf = robustness.walk_forward(B.ledgers, nbk, folds, min_trades=30, blind_runs=2000)
    wf['folds'] = [dict(f, choice=json.loads(f['choice']) if f['choice'] else None) for f in wf['folds']]
    out = dict(split=dict(dev=DEV, val=VAL, oos=OOS), configurations_tested=len(B.res), stages=[{k: v for k, v in s.items() if k != 'table'} for s in log],
               finalists=plat, validation=[dict(cfg=c['cfg'], val=c['val']) for c in cands], raw_reference=dict(dev=B.eval(raw)['dev'], val=B.eval(raw)['val']),
               pick=dict(cfg=pick['cfg'], dev=pick['dev'], val=pick['val']) if pick else None, verdict='PICKED' if pick else 'REJECTED_AT_VALIDATION', walk_forward=wf,
               seconds=round(time.time() - t0))
    (H / 'SEARCH_RESULTS.json').write_text(json.dumps(dict(out, all=list(B.res.values()), stage_tables=log), default=str), encoding='utf-8')
    (H / 'FINAL.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    print(json.dumps({k: out[k] for k in ('configurations_tested', 'finalists', 'validation', 'raw_reference', 'pick', 'verdict')}, indent=1, default=str))
    print('WF', json.dumps({k: wf[k] for k in ('folds', 'chained', 'blind', 'verdict')}, default=str))


def oos():
    F = json.loads((H / 'FINAL.json').read_text()); D = E.Data(); res = {}
    W = dict(dev=DEV, val=VAL, oos=OOS, all=('2019-01-01', '2026-11-28'), oos_last_year=('2025-11-28', '2026-11-28'))
    for name, c in (('pick', F['pick']['cfg'] if F['pick'] else None), ('raw', E.RAW)):
        if c is None: continue
        tr = E.run(D, c, '2019-01-01', '2026-11-28')
        res[name] = dict(cfg=c, windows={w: E.stats(tr, *v) for w, v in W.items()},
                         years={str(y): E.stats(tr, f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else '2026-11-28')['total_r'] for y in range(2019, 2027)})
    p = res.get('pick')
    if p: res['oos_gate'] = dict(total_positive=p['windows']['oos']['total_r'] > 0, pf_ge_110=(p['windows']['oos']['pf'] or 0) >= 1.10)
    (H / 'OOS.json').write_text(json.dumps(res, indent=1, default=str), encoding='utf-8'); print(json.dumps(res, indent=1, default=str))


if __name__ == '__main__':
    {'search': search, 'oos': oos}[sys.argv[1]]()
