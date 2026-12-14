"""No-guard FTMO 1-Step challenge (same f1_profile engine as the guarded runs, guard=False), 0.5% per trade. CURNG = current (A12), CN0NG = DI ON base, CN8NG = DI ON + all 8."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; AFD = H.parent / 'Best 1-Step Audit Fixes 2026-12-11'
sys.path.insert(0, str(AFD))


def run(name):
    import guard_a as GA; GA.H = H; g = GA.G(); S, F1 = g.engines(); F1.FLOOR_BUFFER = -1.0
    g.STREAMS[name] = H / f'INPUTS-{name}.json'; S.CANDIDATES[name] = dict(label=name, guard=False, risks=('0.50',), members=None); F1.R = H; F1.main(name, '0.50'); return name


if __name__ == '__main__':
    with ProcessPoolExecutor(3) as ex:
        for n in ex.map(run, ['CURNG', 'CN0NG', 'CN8NG']): print('finished', n, flush=True)
