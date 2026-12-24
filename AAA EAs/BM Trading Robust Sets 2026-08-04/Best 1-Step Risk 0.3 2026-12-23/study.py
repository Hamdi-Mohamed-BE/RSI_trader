"""2026-12-23 owner: "what happens if we risk only 0.3% on 100k show me full data". Current Best 1-Step (12 EAs, Donchian, Nasdaq DI ON) = INPUTS-DION of
Best 1-Step Nasdaq DI Off vs On 2026-12-22 (same stream as its 0.5% result). Same frozen engine (Best 1-Step USDJPY Replace 2026-12-21 job: FTMO 1-Step guard as installed,
$100k, 2020-01-01 -> 2026-12-15, MC 2,000, REINSTALL funded) with risk 0.30% per EA instead of 0.50% (guard per-entry cap 0.3% of balance; 2.5% open-risk cap and daily reserve unchanged).
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" """
import importlib.util
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('rep', B / 'Best 1-Step USDJPY Replace 2026-12-21/study.py'); M = importlib.util.module_from_spec(s); s.loader.exec_module(M); M.H = H
R = '0.30'


def job(j):
    kind, name = j; SM = M.load('s13', M.S13 / 'sims.py'); SM.H = H; SM.SIM_START, SM.END, SM.SEG = M.START, M.END, M.SEG; SM.STREAM[name] = name
    g, S, F1 = SM.engines(name); S.CANDIDATES[name]['risks'] = (R,)
    for mod in {id(x): x for x in (S, F1, getattr(S, 'C', None), getattr(F1, 'C', None)) if x is not None}.values():
        rk = getattr(mod, 'RISKS', None)
        if isinstance(rk, dict) and '0.50' in rk and R not in rk: rk[R] = rk['0.50'] * 0.6   # 0.30 = 0.6 x the 0.50 entry, in whatever unit it is stored
    if kind == 'ch': F1.main(name, R)
    else: g.engines = lambda: (S, F1); g.funded(name, R, 'REINSTALL')
    return j


if __name__ == '__main__':
    with ProcessPoolExecutor(3) as ex:
        for j in ex.map(job, [('fu', 'R03'), ('ch', 'R03'), ('ch', 'R03NG')]): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
