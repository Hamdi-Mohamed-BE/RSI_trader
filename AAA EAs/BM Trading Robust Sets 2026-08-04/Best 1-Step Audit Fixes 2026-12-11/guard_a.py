"""CoTrader audit 2026-12-11 step 8: guarded FTMO 1-Step sims, same frozen engines and settings as Best 1-Step Final 13 2026-12-08/guard_f13.py
(every EA 0.5%, Nasdaq factor 1, floor buffer OFF, withdrawals accepted = REINSTALL), on the corrected rosters:
A12 = challenge roster (no Asia Breakout, no Relative Strength), A13 = funded roster (+ Relative Strength).
Run from AAA EAs/EA store: uv run --with pandas --with numpy python "<this>" [workers]"""
import importlib.util, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; MOMD = H.parent / 'Best 1-Step Add Morning Momentum 2026-12-04'
JOBS = [('ch', 'A12'), ('ch', 'A13'), ('fu', 'A12'), ('fu', 'A13')]


def G():
    s = importlib.util.spec_from_file_location('guard1', MOMD / 'guard.py'); g = importlib.util.module_from_spec(s); s.loader.exec_module(g); g.H = H; return g


def out_file(j): return H / (f'F1P-{j[1]}-0.50.json' if j[0] == 'ch' else f'F1F-{j[1]}-0.50-REINSTALL.json')


def run(job):
    kind, name = job; g = G(); S, F1 = g.engines()
    g.STREAMS[name] = H / f'INPUTS-{name}.json'; S.CANDIDATES[name] = dict(label=name, guard=True, risks=('0.50',), members=None)
    F1.FLOOR_BUFFER = -1.0
    if kind == 'ch': F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return job


if __name__ == '__main__':
    todo = [j for j in JOBS if not out_file(j).exists()]
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
