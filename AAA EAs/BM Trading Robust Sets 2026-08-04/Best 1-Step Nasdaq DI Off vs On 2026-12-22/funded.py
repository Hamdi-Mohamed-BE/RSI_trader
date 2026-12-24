"""2026-12-23 owner: "pass rate median payout monthly ... when di is on or off overall" - funded REINSTALL sims for DION / DIOFF (challenge results already in F1P-*). Same engine as study.py."""
import importlib.util, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py'); S = importlib.util.module_from_spec(s); s.loader.exec_module(S)
def run(j): return S.M.job(j)
if __name__ == '__main__':
    todo = [j for j in (('fu', 'DION'), ('fu', 'DIOFF')) if not S.M.out_file(j).exists()]
    with ProcessPoolExecutor(2) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
