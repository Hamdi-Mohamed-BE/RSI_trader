"""Stage 2 of the three-profile plan (study.py docstring): each searched profile (INPUTS-PA/PB/PC, + NG) through the frozen guarded FTMO 1-Step engine of the current profile
(Best 1-Step 13 Since 2019 sims.py via the USDJPY Replace job pattern; guard as installed, 0.5% per EA, MC 2,000, funded REINSTALL, 2020-01-01 -> 2026-12-15).
Extra symbol specs as in the ETH / DAX studies (ETHUSD, DE30). UK100 is already in the engine. Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" """
import importlib.util
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
ETH_SPEC = dict(contract=1, leverage=1, minimum=0.1, step=0.01, maximum=1000); DE_SPEC = dict(contract=1, leverage=15, minimum=0.07, step=0.01, maximum=300)
def load(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def job(j):
    kind, name = j; REP = load('rep', B / 'Best 1-Step USDJPY Replace 2026-12-21/study.py'); REP.H = H; SM = REP.load('s13', REP.S13 / 'sims.py'); SM.H = H
    SM.SIM_START, SM.END, SM.SEG = REP.START, REP.END, REP.SEG; SM.STREAM[name] = name
    g, S, F1 = SM.engines(name); prev = S.T.splan_for

    def splan_for(window):
        p = prev(window); sp = p['risk']['specs']; sp.setdefault('ETHUSD', dict(ETH_SPEC)); sp.setdefault('DE30', dict(DE_SPEC)); return p
    S.T.splan_for = splan_for
    if kind == 'ch': F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return j


if __name__ == '__main__':
    J = [(k, n) for n in ('PA', 'PB', 'PC') for k in ('ch', 'fu')] + [('ch', n + 'NG') for n in ('PA', 'PB', 'PC')]
    with ProcessPoolExecutor(3) as ex:
        for j in ex.map(job, J): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
