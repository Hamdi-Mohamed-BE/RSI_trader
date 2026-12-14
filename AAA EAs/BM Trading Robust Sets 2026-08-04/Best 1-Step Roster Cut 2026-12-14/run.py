"""2026-12-14 owner: FTMO 1-Step guarded sims of three Best 1-Step rosters (same frozen engines / settings as Best 1-Step Audit Fixes 2026-12-11/guard_a.py:
every EA 0.5%, Nasdaq factor 1, floor buffer OFF, withdrawals accepted = REINSTALL). Baselines A12 (challenge) / A13 (funded) are reused from that folder.
C11/F11 = minus Selective V3 (funded also minus Relative Strength); C9/F9 = also minus XAU RSI VWAP and 3 Way Gold. In-sample.
Run from AAA EAs/EA store: uv run --with pandas --with numpy python "<this>" [workers]"""
import importlib.util, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; MOMD = H.parent / 'Best 1-Step Add Morning Momentum 2026-12-04'
JOBS = [('ch', 'C11'), ('ch', 'C9'), ('fu', 'F11'), ('fu', 'F9')]


def G():
    s = importlib.util.spec_from_file_location('guard1', MOMD / 'guard.py'); g = importlib.util.module_from_spec(s); s.loader.exec_module(g); g.H = H; return g


def out_file(j): return H / (f'F1P-{j[1]}-0.50.json' if j[0] == 'ch' else f'F1F-{j[1]}-0.50-REINSTALL.json')


def run(job):
    kind, name = job; g = G(); S, F1 = g.engines()
    g.STREAMS[name] = H / f'INPUTS-{name}.json'; S.CANDIDATES[name] = dict(label=name, guard=True, risks=('0.50',), members=None)
    F1.FLOOR_BUFFER = -1.0
    if kind == 'ch': F1.R = H; F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return job


if __name__ == '__main__':
    todo = [j for j in JOBS if not out_file(j).exists()]
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
