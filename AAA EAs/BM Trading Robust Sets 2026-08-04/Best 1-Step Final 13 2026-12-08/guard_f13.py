"""2026-12-08 owner: "remove uk dip from profile" -> final 13 EAs = B13 - UK100 Monday dip + Nasdaq Efficiency Breakout (INPUTS-F13 = Add Viewer Nasdaq INPUTS-NX minus uk100-monday-dip). Copied from Add Viewer Nasdaq guard3.py, itself (copied from Best 1-Step Add Gotobi 2026-12-08/guard3.py; base B13 = that study's GT results) Guarded FTMO 1-Step sim, profile AS BUILT (guard2.py settings: every EA 0.5%, Nasdaq factor 1, guard floor buffer OFF, withdrawals accepted = REINSTALL
arithmetic) for BASE = INPUTS-NEWNF (12 EAs) and GT = + Gotobi lane (build.py); BASE results copied from the Relative Strength study (same stream, same engines). Engines frozen (guard.py of the Morning Momentum study, outputs redirected
to this folder). Challenge: F1P-<name>-0.50.json; funded: F1F-<name>-0.50-REINSTALL.json. Run from AAA EAs/EA store: uv run --with pandas --with numpy python "<this>" [workers]"""
import importlib.util, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; MOMD = H.parent / 'Best 1-Step Add Morning Momentum 2026-12-04'
JOBS = [('fu', 'F13'), ('ch', 'F14'), ('fu', 'F14')]   # F14 = F13 + Relative Strength (owner 2026-12-08)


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
