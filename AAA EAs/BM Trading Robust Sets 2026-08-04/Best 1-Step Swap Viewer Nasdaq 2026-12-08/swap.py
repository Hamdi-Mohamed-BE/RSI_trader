"""Owner 2026-12-08: "if we had to replace one old EA with this new one? which one will be and what is the difference?"
Streams: INPUTS-NX of `Best 1-Step Add Viewer Nasdaq 2026-12-08` (B13 + Viewer Nasdaq EXIT lane) minus one of the 13 profile EAs -> SW_<i>.
Engines frozen = that study's guard3.py (guard.py of the Morning Momentum study): guarded FTMO 1-Step $100k, profile as built (0.5%, floor buffer OFF, withdrawals accepted).
Run from AAA EAs/EA store: uv run --with pandas --with numpy python "<this>" build | ch [workers] | fu <name,...> [workers]"""
import importlib.util, json, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; ADD = H.parent / 'Best 1-Step Add Viewer Nasdaq 2026-12-08'
EAS = ['nasdaq-5m-candle-momentum', 'overnight-bias-orb', 'usdjpy-london-open-momentum', 'gold-breakout-ql-a', 'usdjpy-gotobi', '3-way-gold#930930101', 'xau-rsi-vwap', 'ema3',
       'asia-breakout', 'twin-mom', 'uk100-monday-dip', 'orb-volume-profile-volume-confirmed', 'us100-selective-orb-v3']
NAME = {f'SW{i:02d}': ea for i, ea in enumerate(EAS)}
W = {'all': ('2021-10-07', '2026-10-06'), 'dev': ('2021-10-07', '2023-10-06'), 'val': ('2023-10-06', '2024-10-06'), 'oos': ('2024-10-06', '2026-10-06'), 'last12m': ('2025-10-06', '2026-10-06')}
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
ep = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp()  # noqa: E731


def stats(D):
    t1 = D['year_end_exclusive_epoch']; out = {}
    for w, (a, b) in W.items():
        C = sorted([c for c in D['candidates'] if ep(a) <= (c['cl'] or t1 - 1) < ep(b)], key=lambda c: c['cl'] or t1 - 1); r = [R(c) for c in C]
        mon = (ep(b) - ep(a)) / 86400 / 30.4375; eq = pk = dd = 0.0; day = defaultdict(float)
        for c, x in zip(C, r): eq += x; pk = max(pk, eq); dd = max(dd, pk - eq); day[datetime.fromtimestamp(c['cl'] or t1 - 1, timezone.utc).date()] += x
        g = sum(x for x in r if x > 0); l = -sum(x for x in r if x < 0)
        out[w] = dict(trades=len(C), per_month=round(len(C) / mon, 1), per_day=round(len(C) / (mon * 21.74), 2), R=round(sum(r), 1), PF=round(g / l, 3), closed_dd_R=round(dd, 1), worst_day_R=round(min(day.values()), 2))
    return out


def build():
    nx = json.loads((ADD / 'INPUTS-NX.json').read_text()); meta = {k: v for k, v in nx.items() if k != 'candidates'}; res = {}
    for n in ('B13', 'NX'): res[n] = stats(json.loads((ADD / f'INPUTS-{n}.json').read_text()))
    for n, ea in NAME.items():
        C = [c for c in nx['candidates'] if c['ea'] != ea]; assert len(C) < len(nx['candidates'])
        D = dict(meta, candidates=C); (H / f'INPUTS-{n}.json').write_text(json.dumps(D)); res[n] = dict(out=ea, **stats(D))
    (H / 'STATS.json').write_text(json.dumps(res, indent=1)); print({n: (v.get('out', n), v['all']['R'], v['all']['closed_dd_R'], v['all']['worst_day_R']) for n, v in res.items()})


def G():
    s = importlib.util.spec_from_file_location('g3', ADD / 'guard3.py'); g3 = importlib.util.module_from_spec(s); s.loader.exec_module(g3)
    g = g3.G(); g.H = H; return g


def run(job):
    kind, name = job; g = G(); S, F1 = g.engines()
    g.STREAMS[name] = H / f'INPUTS-{name}.json'; S.CANDIDATES[name] = dict(label=name, guard=True, risks=('0.50',), members=None); F1.FLOOR_BUFFER = -1.0
    if kind == 'ch': F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return job


def out_file(j): return H / (f'F1P-{j[1]}-0.50.json' if j[0] == 'ch' else f'F1F-{j[1]}-0.50-REINSTALL.json')


if __name__ == '__main__':
    if sys.argv[1] == 'build': build(); sys.exit()
    names = list(NAME) if sys.argv[1] == 'ch' else sys.argv[2].split(','); workers = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 6
    todo = [(sys.argv[1], n) for n in names if not out_file((sys.argv[1], n)).exists()]
    with ProcessPoolExecutor(workers) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
