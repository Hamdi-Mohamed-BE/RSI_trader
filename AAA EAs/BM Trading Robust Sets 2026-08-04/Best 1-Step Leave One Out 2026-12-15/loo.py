"""Leave-one-out of BEST1STEP-20261215-12EA (RULES.md). Reuses `Best 1-Step 13 Since 2019 2026-12-15/sims.py` engines with H = this folder.
uv run --with pandas python loo.py streams | loo.py [workers] | loo.py report"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; S13 = H.parent / 'Best 1-Step 13 Since 2019 2026-12-15'
spec = importlib.util.spec_from_file_location('s13', S13 / 'sims.py'); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
M.H = H
EAS = ['nasdaq-5m-candle-momentum', 'gold-breakout-ql-a', 'viewer-ndq-nx', 'overnight-bias-orb', 'usdjpy-london-open-momentum', 'usdjpy-gotobi', 'xau-rsi-vwap',
       '3-way-gold#930930101', 'ema3', 'twin-mom', 'orb-volume-profile-volume-confirmed', 'us100-selective-orb-v3']
NAMES = {f'L{i:02d}': ea for i, ea in enumerate(EAS, 1)}
M.STREAM = {n: n for n in list(NAMES) + ['B00']}
JOBS = [(k, n) for n in NAMES for k in ('ch', 'fu')] + [('ch', 'B00')]   # B00 = full 12-EA stream: must reproduce the baseline F1P-C13


def run(job): return M.run(job)   # local wrapper: worker processes re-import this file


def streams():
    d = json.loads((S13 / 'INPUTS-C13S.json').read_text(encoding='utf-8')); (H / 'INPUTS-B00.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
    for n, ea in NAMES.items():
        e = dict(d, candidates=[c for c in d['candidates'] if c['ea'] != ea], _note=d['_note'] + f'; leave-one-out without {ea}')
        (H / f'INPUTS-{n}.json').write_text(json.dumps(e, separators=(',', ':')), encoding='utf-8'); print(n, ea, len(e['candidates']))


if __name__ == '__main__':
    if sys.argv[1:2] == ['streams']: streams(); sys.exit()
    todo = sorted([j for j in JOBS if not M.out_file(j).exists()], key=lambda j: j[0] != 'fu')   # funded first (slowest)
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
