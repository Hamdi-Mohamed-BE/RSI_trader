"""2026-12-23 owner: "ideally add A1 and B2 only and sim those" -> variant ADD_A1B2 = CUR + A1 + B2 (14 EAs), same engine / rule as study.py (added after the first 6 variants started)."""
import importlib.util, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py'); S = importlib.util.module_from_spec(s); s.loader.exec_module(S)


def run(j): return S.M.job(j)


if __name__ == '__main__':
    todo = [j for j in (('ch', 'ADD_A1B2'), ('fu', 'ADD_A1B2')) if not S.M.out_file(j).exists()]
    with ProcessPoolExecutor(2) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
