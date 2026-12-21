"""2026-12-21 owner ("do it"): current Best 1-Step (12 EAs) vs the same profile without XAU RSI VWAP (11 EAs), because MT5 vs Python Ticks 2026-12-21 found the EA out of line
(+17.5R in MT5 vs +5.4R on Dukascopy ticks, gross, from 2020). Same engine, window (2020-01-01 -> 2026-12-15), risk and seeds as Best 1-Step USDJPY Replace 2026-12-21;
CUR / CURNG results are taken from that study unchanged. Decision rule fixed before the run: removing is acceptable if, versus CUR, MC pass <=180 d is not more than 1 point lower,
MC lost not more than 1 point higher and the funded 3-year median not more than 5% lower. The streams use the MT5 trades, so they flatter keeping RSI VWAP.
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" """
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; REP = H.parent / 'Best 1-Step USDJPY Replace 2026-12-21'
s = importlib.util.spec_from_file_location('rep', REP / 'study.py'); M = importlib.util.module_from_spec(s); s.loader.exec_module(M); M.H = H
JOBS = [('fu', 'NORSI'), ('ch', 'NORSI'), ('ch', 'NORSING')]


def run(j): return M.job(j)


if __name__ == '__main__':
    d = json.loads((REP / 'INPUTS-CUR.json').read_text(encoding='utf-8')); n = len(d['candidates'])
    d['candidates'] = [c for c in d['candidates'] if c['ea'] != 'xau-rsi-vwap']; d['_note'] += '; minus XAU RSI VWAP'
    assert len({c['ea'] for c in d['candidates']}) == 11
    for k in ('NORSI', 'NORSING'): (H / f'INPUTS-{k}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
    print('trades', n, '->', len(d['candidates']), flush=True)
    with ProcessPoolExecutor(3) as ex:
        for j in ex.map(run, [j for j in JOBS if not M.out_file(j).exists()]): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
