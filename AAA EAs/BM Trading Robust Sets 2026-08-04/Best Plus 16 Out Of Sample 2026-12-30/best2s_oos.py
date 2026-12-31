"""Out-of-sample check for best2s.py: starts 2020-01-02 -> 2021-06-30 on INPUTS-CMP_{STD,BP18}_OOS (not used to pick rosters / risks). -> BEST2S_OOS.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'Three Profiles 2026-12-24/firm_guards'))
import ftmo2step as F2


def init(nm):
    from firm_engine import load
    f = H / f'INPUTS-CMP_{nm}_OOS.json'; E = load(f); F2.G.update(E=E, D0=date.fromisoformat(json.loads(f.read_text())['window'][0]), first=np.searchsorted(E['day'], np.arange(E['nd'] + 1)))


def main():
    out = {}; ss = F2.starts(date(2020, 1, 2), date(2021, 6, 30))
    for nm, lab in (('STD', 'Steady 12'), ('BP18', 'Best Plus 16')):
        with ProcessPoolExecutor(11, initializer=init, initargs=(nm,)) as ex:
            for r in (.0025, .004, .005):
                sm = F2.summ(list(ex.map(F2.one, [(s, (r, 0, 0, 1), (r, 0, 0, 0)) for s in ss], chunksize=24))); k = f'{lab} {r*100:.2f}%'; out[k] = sm; print(k, json.dumps(sm), flush=True)
    (H / 'BEST2S_OOS.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__': main()
