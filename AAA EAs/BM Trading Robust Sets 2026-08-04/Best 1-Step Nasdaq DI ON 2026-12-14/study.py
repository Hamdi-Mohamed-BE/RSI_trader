"""2026-12-14 owner: "apply DI filter on Nasdaq 5M by default and show me current vs old results".
Current roster streams (Best 1-Step Audit Fixes 2026-12-11: A12 challenge / A13 funded, Nasdaq 5M DI OFF at 1.0x). The Nasdaq 5M lane is rebuilt from the
native Model 4 REPLACE ledgers (Nasdaq 5M Carry Fix 2026-11-09: REPLACE = DI OFF control, REPLACE_DION = DI ON), 1R = 1% of balance at entry, 5-min marks from
Exness USTEC M1, x1.0, same weekend / holiday flat transform. OFF arm = control (must land close to A12/A13). Guarded FTMO 1-Step engine as guard_a.py (0.5%).
Run from AAA EAs/EA store: uv run --with pandas --with numpy python "<this>" build | run [workers] | table"""
import gzip, importlib.util, json, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; CF = B / 'Nasdaq 5M Carry Fix 2026-11-09/native'; AF = B / 'Best 1-Step Audit Fixes 2026-12-11'; MOMD = B / 'Best 1-Step Add Morning Momentum 2026-12-04'
NAS = 'nasdaq-5m-candle-momentum'; ARMS = {'OFF': 'REPLACE', 'ON': 'REPLACE_DION'}
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
ep = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def lane(key, W, t0, t1):
    x = np.load(B / 'FTMO vs Exness 2026-11-24/exness/USTEC_m1.npy'); bt = x[:, 0].astype('int64'); bc = x[:, 4]; cls = W.sym_class('USTEC')
    T = sorted(json.loads(gzip.open(CF / f'nw-USTEC-{key}-all' / 'trades.json.gz').read()), key=lambda t: t['close_time']); bal = 10000.0; out = []; st = Counter()
    for i, t in enumerate(T):
        risk = 0.01 * bal; bal += t['net_profit']; op, cl = ep(t['open_time']), ep(t['close_time'])
        if not (t0 <= op < t1): continue
        v = t['volume']; side = 1 if t['side'] == 'Long' else -1; move = (t['close_price'] - t['open_price']) * side
        ppl = t['gross_profit'] / (move * v) if abs(move) > 1e-9 else 1.0; marks = []
        for m in range(op - op % 300 + 300, min(cl, t1), 300):
            k = np.searchsorted(bt, m, 'right') - 1
            if k >= 0: marks.append([m, (bc[k] - t['open_price']) * side * ppl])
        c = dict(id=f'{NAS}|{key}|{i}', ea=NAS, symbol='USTEC', position_id=i, op=op, cl=cl if cl < t1 else None, side=t['side'], open_price=t['open_price'],
                 close_price=t['close_price'], unit_risk=risk / v, source_volume=v, entry_unit_cost=t['commission'] / v, unit_gross=t['gross_profit'] / v,
                 unit_commission=t['commission'] / v, unit_swap=t['swap'] / v, marks=marks, end_censored=cl >= t1, sl=t.get('sl', 0.0), tp=t.get('tp', 0.0), source_forced_close_epoch=None)
        if W.in_flat(op, cls): st['removed'] += 1; continue
        f = W.first_flat(op, cl, cls)
        if f is not None:
            mk = [m for m in marks if m[0] < f]
            c.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, unit_swap=c['unit_swap'] * (f - op) / max(1, cl - op), marks=mk, weekend_flat_cut=True); st['cut'] += 1
        out.append(c)
    return out, st


def build():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); info = {}
    for roster in ('A12', 'A13'):
        base = json.loads((AF / f'INPUTS-{roster}.json').read_text(encoding='utf-8')); meta = {k: v for k, v in base.items() if k != 'candidates'}
        t0, t1 = int(base['year_begin_epoch']), int(base['year_end_exclusive_epoch']); old = [c for c in base['candidates'] if c['ea'] == NAS]
        info[roster] = dict(installed_lane=dict(trades=len(old), r=round(sum(R(c) for c in old), 1)))
        for arm, key in ARMS.items():
            ln, st = lane(key, W, t0, t1); allc = [c for c in base['candidates'] if c['ea'] != NAS] + ln
            (H / f'INPUTS-{roster}_{arm}.json').write_text(json.dumps(dict(meta, candidates=allc), separators=(',', ':')), encoding='utf-8')
            rr = [R(c) for c in ln]; g = sum(v for v in rr if v > 0); l_ = -sum(v for v in rr if v < 0)
            info[roster][arm] = dict(nasdaq_trades=len(ln), per_month=round(len(ln) / 60, 2), nasdaq_r=round(sum(rr), 1), nasdaq_pf=round(g / l_, 3), transform=dict(st),
                                     profile_trades=len(allc), profile_per_month=round(len(allc) / 60, 1), profile_r=round(sum(R(c) for c in allc), 1))
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(info, indent=1))


def run(job):
    kind, name = job; g = load('guard1', MOMD / 'guard.py'); g.H = H; S, F1 = g.engines()
    g.STREAMS[name] = H / f'INPUTS-{name}.json'; S.CANDIDATES[name] = dict(label=name, guard=True, risks=('0.50',), members=None); F1.FLOOR_BUFFER = -1.0
    if kind == 'ch': F1.R = H; F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return job


JOBS = [('ch', 'A12_ON'), ('ch', 'A12_OFF'), ('fu', 'A13_ON'), ('fu', 'A13_OFF')]
if __name__ == '__main__':
    if sys.argv[1] == 'build': build()
    elif sys.argv[1] == 'run':
        todo = [j for j in JOBS if not (H / (f'F1P-{j[1]}-0.50.json' if j[0] == 'ch' else f'F1F-{j[1]}-0.50-REINSTALL.json')).exists()]
        with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 4) as ex:
            for j in ex.map(run, todo): print('finished', *j, flush=True)
        print('ALL DONE', flush=True)
