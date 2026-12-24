"""2026-12-21 owner: "show me profile results diff if we remove all eas that made less then 50R overall vs current final version".
Current final = BEST1STEP-20261221-DONCHIAN-12EA (stream S_3WG of Best 1-Step Add Donchian 2026-12-21, 2020-01-01 -> 2026-12-15, every EA 0.5%).
EA R over that window (same stream): Nasdaq Efficiency Breakout 234.5, Overnight Bias ORB 126.1, Nasdaq 5M 119.3, Morning Momentum 112.9, USDJPY London 111.4, Gotobi 102.2,
Gold Breakout QL 93.1 | under 50R, removed: Donchian 43.1, EMA3 25.3, ORB VP Volume Confirmed 25.2, XAU RSI VWAP 14.3, US100 Selective ORB V3 9.2.
CUT7 = the 7 EAs >= 50R. CUR = the current stream (its guarded challenge / funded results are the Donchian study's S_3WG; CURNG run here for the no-guard comparison).
Engine, window, seeds and guard as Best 1-Step USDJPY Replace 2026-12-21. Selection is in-sample (the cut uses the same history it is tested on).
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" stream | sims [workers] | table"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; DON = B / 'Best 1-Step Add Donchian 2026-12-21'
s = importlib.util.spec_from_file_location('sym', B / 'Best 1-Step By Symbol 2026-12-21/study.py'); Y = importlib.util.module_from_spec(s); s.loader.exec_module(Y); M = Y.M; M.H = H
JOBS = [('fu', 'CUT7'), ('ch', 'CUT7'), ('ch', 'CUT7NG'), ('ch', 'CURNG')]


def stream():
    base = json.loads((DON / 'INPUTS-S_3WG.json').read_text(encoding='utf-8')); cs = base['candidates']; st0, *_ = Y.stats(cs)
    keep = [k for k, (n, r) in st0['by_ea'].items() if r >= 50]; drop = [k for k in st0['by_ea'] if k not in keep]; print('keep', keep, '\ndrop', drop); assert len(keep) == 7
    x = [c for c in cs if c['ea'] in keep]; out = dict(CUR=st0, CUT7=Y.stats(x)[0], kept=keep, dropped=drop)
    for n, v in (('CUT7', x), ('CUT7NG', x), ('CURNG', cs)): (H / f'INPUTS-{n}.json').write_text(json.dumps(dict(base, candidates=v, _note=base['_note'] + f'; {n}'), separators=(',', ':')), encoding='utf-8')
    (H / 'STREAMS.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); [print(k, json.dumps({q: w for q, w in out[k].items() if q != 'by_ea'})) for k in ('CUR', 'CUT7')]


def table():
    S = json.loads((H / 'STREAMS.json').read_text()); out = {}
    for k, d, n in (('CUR', DON, 'S_3WG'), ('CUT7', H, 'CUT7')):
        m = json.loads((d / f'F1P-{n}-0.50.json').read_text()); f = json.loads((d / f'F1F-{n}-0.50-REINSTALL.json').read_text()); g = json.loads((H / f'F1P-{k}NG-0.50.json').read_text())
        out[k] = dict(S[k], challenge={q: m['mc'][q] for q in ('pass_30', 'pass_60', 'pass_90', 'pass_180', 'breach', 'median_days')}, hist={q: (m['hist'][q]['pass_180'], m['hist'][q]['breach']) for q in ('dev', 'val', 'oos', 'all')},
                      funded={q: f['mc'][q] for q in ('monthly_income_while_alive_median', 'income_total_median', 'income_total_mean', 'ended_by_12m', 'ended_by_36m', 'first_payout_day_median', 'first_payout_median')},
                      no_guard={q: g['mc'][q] for q in ('pass_60', 'pass_180', 'breach', 'median_days')})
        print(k, json.dumps({q: v for q, v in out[k].items() if q not in ('by_ea', 'years')}))
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


def run(j): return M.job(j)


if __name__ == '__main__':
    if sys.argv[1] == 'stream': stream(); sys.exit()
    if sys.argv[1] == 'table': table(); sys.exit()
    todo = [j for j in JOBS if not M.out_file(j).exists()]; print('todo', todo, flush=True)
    with ProcessPoolExecutor(4) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
