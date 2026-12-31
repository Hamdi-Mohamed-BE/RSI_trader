"""Owner 2026-12-31 "faster challenge pass, as long as pass rate is 50%+": 2-Step challenge risk 0.25-1.0% (close at target), funded back to 0.25% (Best Plus 16) / own risk.
Profiles STD / BP18, windows IN 2022-25 starts and unseen OOS 2020-21 starts. Same engine as ftmo2step.py. -> FAST2S.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'Three Profiles 2026-12-24/firm_guards'))
import ftmo2step as F2


def init(nm, w):
    from firm_engine import load
    f = H / f'INPUTS-CMP_{nm}_{w}.json'; E = load(f); F2.G.update(E=E, D0=date.fromisoformat(json.loads(f.read_text())['window'][0]), first=np.searchsorted(E['day'], np.arange(E['nd'] + 1)))


def main():
    out = {}; W = {'IN': F2.starts(date(2022, 1, 3), date(2025, 12, 15)), 'OOS': F2.starts(date(2020, 1, 2), date(2021, 6, 30))}
    for nm in ('BP18', 'STD'):
        for w, ss in W.items():
            with ProcessPoolExecutor(11, initializer=init, initargs=(nm, w)) as ex:
                for r in (.0025, .004, .005, .006, .0075, .01):
                    res = list(ex.map(F2.one, [(s, (r, 0, 0, 1), (.0025, 0, 0, 0)) for s in ss], chunksize=24)); n = len(res)
                    pd_ = [x['pass_days'] for x in res if x['ch'] == 'passed']
                    sm = dict(pass_30=round(100 * sum(d <= 30 for d in pd_) / n, 1), pass_60=round(100 * sum(d <= 60 for d in pd_) / n, 1), pass_any=round(100 * len(pd_) / n, 1),
                              lost=round(100 * sum(x['ch'] == 'breach' for x in res) / n, 1), median_days=int(np.median(pd_)) if pd_ else None,
                              funded_lost_12m=F2.summ(res)['funded_lost_12m'])
                    k = f'{nm} {w} {r*100:.2f}%'; out[k] = sm; print(k, sm, flush=True)
    (H / 'FAST2S.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__': main()
