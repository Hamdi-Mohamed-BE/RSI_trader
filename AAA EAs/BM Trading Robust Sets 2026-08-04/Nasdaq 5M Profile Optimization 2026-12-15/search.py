"""Staged search (PLAN.md). Each stage = one parallel MT5 optimisation over the whole period; selection reads development trades only.
uv run --with pandas python search.py [A|B|C|D|all]   -> native/<stage>/results.json + STAGES.json (development metrics only)"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import runner, make_ea
H = Path(__file__).resolve().parent
ep = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp()
WIN = {'dev': (ep('2019-07-16'), ep('2023-12-15')), 'val': (ep('2023-12-15'), ep('2024-12-15')), 'oos': (ep('2024-12-15'), ep('2026-12-15'))}
TIMING = [(5, 9, 30), (5, 9, 35), (5, 9, 40), (5, 9, 45), (5, 10, 0), (15, 9, 30), (15, 9, 45), (15, 10, 0)]
EMA = [8, 12, 20, 34, 50]; DI = [0, 7, 14, 21]; SHORT = [1, 0]
SLOPE = [0, 1]; MINBODY = [0.0, 0.3]; MAXDIST = [0.0, 2.0]; MINDIST = [0.0, 0.25]; RV = [(0, 0.0), (20, 1.2)]
STOP = [(0, 4.0, 0.6), (0, 6.0, 0.6), (0, 8.0, 0.6), (2, 6.0, 0.6), (1, 6.0, 0.6)]           # ATR4, ATR6, ATR8, 0.60% of price, signal candle + 0.1 ATR
STOPN = ['ATR4', 'ATR6', 'ATR8', '0.60%', 'candle']
TRAIL = [(0, 6.0, 1.0), (1, 4.0, 0.0), (1, 4.0, 1.0), (1, 6.0, 0.0), (1, 6.0, 1.0), (1, 8.0, 1.0)]
TRAILN = ['off', 'ATR4 from 0R', 'ATR4 from 1R', 'ATR6 from 0R', 'ATR6 from 1R', 'ATR8 from 1R']
TARGET = [(0, 2.5), (1, 3.0), (1, 6.0)]; TARGETN = ['none', '3R', '6R']; CLOSE = [0, 1]
DIMS = ['timing', 'ema', 'di', 'short', 'slope', 'minbody', 'maxdist', 'mindist', 'rv', 'stop', 'trail', 'target', 'close']
GRID = dict(timing=TIMING, ema=EMA, di=DI, short=SHORT, slope=SLOPE, minbody=MINBODY, maxdist=MAXDIST, mindist=MINDIST, rv=RV, stop=STOP, trail=TRAIL, target=TARGET, close=CLOSE)
BASE_IDX = dict(timing=0, ema=1, di=2, short=0, slope=0, minbody=0, maxdist=0, mindist=0, rv=0, stop=1, trail=4, target=0, close=0)   # = make_ea.B0


def case(ix):
    t = TIMING[ix['timing']]; s = STOP[ix['stop']]; tr = TRAIL[ix['trail']]; tg = TARGET[ix['target']]; rv = RV[ix['rv']]
    c = dict(tf=t[0], hh=t[1], mm=t[2], ema=EMA[ix['ema']], di=DI[ix['di']], short=SHORT[ix['short']], slope=SLOPE[ix['slope']], minbody=MINBODY[ix['minbody']],
             maxdist=MAXDIST[ix['maxdist']], mindist=MINDIST[ix['mindist']], rvp=rv[0], rvmin=rv[1], stopmode=s[0], stopatr=s[1], stoppct=s[2],
             trail=tr[0], trailatr=tr[1], trailstart=tr[2], target=tg[0], rr=tg[1], close=CLOSE[ix['close']], wf=1)
    return c


def key(ix): return tuple(ix[d] for d in DIMS)


def label(ix):
    t = TIMING[ix['timing']]; out = [f"M{t[0]} {t[1]:02d}:{t[2]:02d}", f"EMA{EMA[ix['ema']]}", f"DI{DI[ix['di']]}" if DI[ix['di']] else 'DI off', 'both' if SHORT[ix['short']] else 'long only']
    for d, nm in (('slope', 'slope'), ('minbody', 'body>=0.3ATR'), ('maxdist', 'dist<=2ATR'), ('mindist', 'dist>=0.25ATR'), ('rv', 'relvol>=1.2')):
        if ix[d]: out.append(nm)
    out += [f"stop {STOPN[ix['stop']]}", f"trail {TRAILN[ix['trail']]}", f"target {TARGETN[ix['target']]}"] + (['close 15:55'] if ix['close'] else [])
    return ', '.join(out)


def stats(trades, w):
    a, b = WIN[w]; t = sorted([x for x in trades if a <= x['op'] < b], key=lambda x: x['cl']); r = np.array([x['R'] for x in t])
    months = (b - a) / 86400 / 30.4375; wd = np.busday_count(datetime.fromtimestamp(a, timezone.utc).date(), datetime.fromtimestamp(b, timezone.utc).date())
    if not len(r): return dict(n=0, pm=0, pd=0, R=0.0, PF=None, win=None, dd=0.0, score=-99)
    cum = np.concatenate([[0], np.cumsum(r)]); dd = float(np.max(np.maximum.accumulate(cum) - cum)); w_, l_ = r[r > 0], r[r <= 0]
    pf = float(w_.sum() / -l_.sum()) if l_.sum() < 0 else 99.0
    return dict(n=len(r), pm=len(r) / months, pd=len(r) / wd, R=float(r.sum()), PF=pf, win=100 * len(w_) / len(r), dd=dd, score=float(r.sum()) / max(dd, 1.0))


def eligible(s): return s['n'] >= 200 and s['PF'] is not None and s['PF'] >= 1.15 and s['R'] > 0


def rank_key(s): return (eligible(s), s['score'], s['PF'] or 0)


DB = H / 'DB.json'


def db(): return json.loads(DB.read_text()) if DB.exists() else {}


def run_stage(name, ixs):
    d = db(); todo = []
    for ix in ixs:
        if str(key(ix)) not in d and key(ix) not in [key(x) for x in todo]: todo.append(ix)
    if todo:
        res = runner.batch(name, [case(ix) for ix in todo], model=1)
        for ix, r in zip(todo, res):
            d[str(key(ix))] = dict(ix=ix, stage=name, label=label(ix), trades=[dict(op=t['op'], cl=t['cl'], R=t['R'], side=t['side']) for t in r['trades']],
                                   dev=stats(r['trades'], 'dev'), fails=dict(entry=r['native']['fail_entry'], close=r['native']['fail_close']))
        DB.write_text(json.dumps(d))
    return [d[str(key(ix))] for ix in ixs]


def top(rows, k):
    rows = sorted(rows, key=lambda r: rank_key(r['dev']), reverse=True); out, seen = [], set()
    for r in rows:
        if key(r['ix']) in seen: continue
        seen.add(key(r['ix'])); out.append(r)
        if len(out) == k: break
    return out


def neighbours(ix):
    out = []
    for dname in DIMS:
        for step in (-1, 1):
            j = ix[dname] + step
            if 0 <= j < len(GRID[dname]): out.append(dict(ix, **{dname: j}))
    return out


def stage_a():
    ixs = [dict(BASE_IDX, timing=t, ema=e, di=d, short=s) for t in range(len(TIMING)) for e in range(len(EMA)) for d in range(len(DI)) for s in range(2)]
    return run_stage('A', ixs + [dict(BASE_IDX)])


def stage_b():
    seeds = top([r for r in db().values() if r['stage'] in ('A',)], 6)
    ixs = [dict(s['ix'], slope=a, minbody=b, maxdist=c, mindist=e, rv=f) for s in seeds for a in range(2) for b in range(2) for c in range(2) for e in range(2) for f in range(2)]
    return run_stage('B', ixs)


def stage_c():
    seeds = top([r for r in db().values() if r['stage'] in ('A', 'B')], 6)
    ixs = [dict(s['ix'], stop=a, trail=b, target=c, close=e) for s in seeds for a in range(len(STOP)) for b in range(len(TRAIL)) for c in range(len(TARGET)) for e in range(2)]
    return run_stage('C', ixs)


def stage_d():
    seeds = top([r for r in db().values() if r['stage'] in ('A', 'B', 'C')], 5)
    return run_stage('D', [n for s in seeds for n in neighbours(s['ix'])])


def report():
    d = db(); rows = list(d.values()); b0 = d[str(key(BASE_IDX))]
    out = dict(count=len(rows), eligible=sum(eligible(r['dev']) for r in rows), baseline=dict(label=b0['label'], dev=b0['dev']),
               top=[dict(label=r['label'], stage=r['stage'], dev=r['dev'], ix=r['ix']) for r in top(rows, 25)])
    (H / 'STAGES.json').write_text(json.dumps(out, indent=1))
    print('configs', out['count'], 'eligible (dev PF>=1.15, >=200 trades)', out['eligible'])
    f = lambda s: f"n {s['n']:4d} {s['pm']:5.1f}/m R {s['R']:+7.1f} PF {s['PF']:.2f} DD {s['dd']:5.1f} score {s['score']:5.2f}"
    print('B0  ', f(b0['dev']), b0['label'])
    for r in out['top'][:15]: print(r['stage'], ' ', f(r['dev']), r['label'])


if __name__ == '__main__':
    st = sys.argv[1] if len(sys.argv) > 1 else 'all'
    for s, fn in (('A', stage_a), ('B', stage_b), ('C', stage_c), ('D', stage_d)):
        if st in (s, 'all'): fn(); report()
