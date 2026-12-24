"""2026-12-24 owner: "update all nasdaq 5m with EMA120 +0.5R, DI ON version and re run sim with em and show me what it changes".
Installed Best 1-Step (12 EAs) stream = Best 1-Step Active Risk 2026-12-24 INPUTS-NOSYM (current guard: no per-symbol cap). Only the Nasdaq 5M lane is replaced, by the
native MT5 runs of Nasdaq 5M QuantLab Video 2026-12-24 (installed no-guard EX5, DI ON, 0.5%, $100k, Model 1 on USTEC.exm1 = Exness M1 bars, 2020-01-01 -> 2026-12-19):
  NCUR  = current trail (ATR6 from +1R)   -> CONTROL: same data source as NE120, so the comparison NE120 vs NCUR isolates the trail
  NE120 = EMA120 trail from +0.5R
Lanes built with the profile's own lane() (1R = initial stop, 5-minute marks, weekend / holiday flat); symbol renamed USTEC; commission per lot = the installed lane's median
(custom symbol has none). Same frozen engine, window (2020-01-01 -> 2026-12-15), seeds and guard patch as the Active Risk study. In-sample: the trail was picked from 38 versions.
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" stream | sims [workers]"""
import importlib.util, json, shutil, statistics, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; AR = B / 'Best 1-Step Active Risk 2026-12-24'; VID = B / 'Nasdaq 5M QuantLab Video 2026-12-24'; NAS = 'nasdaq-5m-candle-momentum'
LANES = {'NCUR': 'CUR', 'NE120': 'EMA120_S0.5'}


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


REP = load('rep', B / 'Best 1-Step USDJPY Replace 2026-12-21/study.py')


def stream():
    BD = load('b13', REP.S13 / 'build.py'); BD.H = H; W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = BD.bars()
    base = json.loads((AR / 'INPUTS-NOSYM.json').read_text(encoding='utf-8')); old = [c for c in base['candidates'] if c['ea'] == NAS]
    com = statistics.median(c['unit_commission'] for c in old); rest = [c for c in base['candidates'] if c['ea'] != NAS]
    t0 = base['year_begin_epoch']; po = BD.positions
    print('installed lane', len(old), 'R', round(sum(BD.R(c) for c in old), 1), 'commission per lot', com)
    for k, run in LANES.items():
        dst = H / 'native' / k
        if not dst.exists(): shutil.copytree(VID / 'native' / run, dst)
        BD.NAME[k] = NAS
        def pos(key, _po=po):
            P = _po(key)
            for p in P: p['sym'] = p['sym'].replace('.exm1', '')
            return P
        BD.positions = pos
        cs, st, med = BD.lane(k, W, BR); BD.positions = po
        cs = [dict(c, unit_commission=com, id=c['id'].replace(k, NAS)) for c in cs if c['op'] >= t0]
        r = [BD.R(c) for c in cs]; yr = defaultdict(float)
        for c, v in zip(cs, r): yr[datetime.fromtimestamp(c['op'], timezone.utc).year] += v
        print(k, 'lane', len(cs), 'R', round(sum(r), 1), 'PF', round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), {y: round(v, 1) for y, v in sorted(yr.items())}, st, 'usd/pt', med)
        x = sorted(rest + cs, key=lambda c: (c['op'], c['ea']))
        d = dict(base, candidates=x, _note=base['_note'] + f'; 2026-12-24 Nasdaq 5M lane = {run} (USTEC.exm1 Model 1)')
        for n in (k, k + 'NG'): (H / f'INPUTS-{n}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')


def job(j):
    kind, name = j; SM = load('s13', REP.S13 / 'sims.py'); SM.H = H; SM.SIM_START, SM.END, SM.SEG = REP.START, REP.END, REP.SEG; SM.STREAM[name] = name
    SM.LIM_OLD = SM.LIM_OLD + "\n    if same + risk > 150 * m * k + 1e-7: return 'same_symbol_initial_risk'"   # installed guard: no per-symbol cap (as Active Risk NOSYM)
    g, S, F1 = SM.engines(name)
    if kind == 'ch': F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return j


JOBS = [(k, p) for p in LANES for k in ('ch', 'fu')] + [('ch', p + 'NG') for p in LANES]


def out_file(j): return H / (f'F1P-{j[1]}-0.50.json' if j[0] == 'ch' else f'F1F-{j[1]}-0.50-REINSTALL.json')


if __name__ == '__main__':
    if sys.argv[1] == 'stream': stream(); sys.exit()
    todo = [j for j in JOBS if not out_file(j).exists()]; print('todo', todo, flush=True)
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 6) as ex:
        for j in ex.map(job, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
