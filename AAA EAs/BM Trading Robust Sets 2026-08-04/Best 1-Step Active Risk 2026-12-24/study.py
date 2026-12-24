"""2026-12-24 owner: "risk limit per symbol won't matter as long as the total active trades (only active trades) is +- 2.5% ... show me its new guarded results".
Guarded FTMO 1-Step sims of the installed Best 1-Step (12 EAs, stream = Best 1-Step Add Donchian 2026-12-21 INPUTS-S_3WG = current profile), same frozen engine and
window as that study (2020-01-01 -> 2026-12-15, $100k, 0.5%, MC 2,000, funded REINSTALL). CUR = that study's S_3WG result (with the 3 x per-symbol cap).
NOSYM = identical, but the same-symbol cap removed. The engine never modelled pending orders (only filled trades are active), so "only open trades count" is already the
sim's rule; the live guard change (pending orders not counted) has no sim equivalent beyond this. Run from AAA EAs/EA store: uv run --with numpy --with pandas python study.py"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def job(kind):
    R = load('rep', B / 'Best 1-Step USDJPY Replace 2026-12-21/study.py'); SM = load('s13', R.S13 / 'sims.py'); SM.H = H
    SM.SIM_START, SM.END, SM.SEG = R.START, R.END, R.SEG; SM.STREAM['NOSYM'] = 'NOSYM'
    SM.LIM_OLD = SM.LIM_OLD + "\n    if same + risk > 150 * m * k + 1e-7: return 'same_symbol_initial_risk'"   # remove the per-symbol cap (assert in patch() checks it matched once)
    g, S, F1 = SM.engines('NOSYM')
    if kind == 'ch': F1.main('NOSYM', '0.50')
    else: g.engines = lambda: (S, F1); g.funded('NOSYM', '0.50', 'REINSTALL')
    return kind


if __name__ == '__main__':
    with ProcessPoolExecutor(2) as ex:
        for k in ex.map(job, ['ch', 'fu']): print('finished', k, flush=True)
    print('ALL DONE', flush=True)
