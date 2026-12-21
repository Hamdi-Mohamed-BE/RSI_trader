"""Addendum 1 runs (RULES.md): K01 = without viewer-ndq-nx + overnight-bias-orb at 0.5%; B00 (all 12) at 0.40% / 0.35%. Same frozen engines.
uv run --with pandas python combos.py [workers] | combos.py report"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import loo
M = loo.M; H = loo.H
DROP = {'K01': ['viewer-ndq-nx', 'overnight-bias-orb']}
JOBS = [(k, 'K01', '0.50') for k in ('fu', 'ch')] + [(k, 'B00', r) for r in ('0.40', '0.35') for k in ('fu', 'ch')]


def streams():
    d = json.loads((H / 'INPUTS-B00.json').read_text(encoding='utf-8'))
    for n, eas in DROP.items():
        (H / f'INPUTS-{n}.json').write_text(json.dumps(dict(d, candidates=[c for c in d['candidates'] if c['ea'] not in eas], _note=d['_note'] + f'; without {eas}'),
                                                       separators=(',', ':')), encoding='utf-8')


def out_file(j): return H / (f'F1P-{j[1]}-{j[2]}.json' if j[0] == 'ch' else f'F1F-{j[1]}-{j[2]}-REINSTALL.json')


def run(job):
    kind, name, r = job; M.STREAM[name] = name; g, S, F1 = M.engines(name); S.CANDIDATES[name]['risks'] = (r,)
    if kind == 'ch': F1.main(name, r)
    else: g.engines = lambda: (S, F1); g.funded(name, r, 'REINSTALL')
    return job


if __name__ == '__main__':
    if sys.argv[1:2] == ['report']: sys.exit()
    streams(); todo = [j for j in JOBS if not out_file(j).exists()]
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
