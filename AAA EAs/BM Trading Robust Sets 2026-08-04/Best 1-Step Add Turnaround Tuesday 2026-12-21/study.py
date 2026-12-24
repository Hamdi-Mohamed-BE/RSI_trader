"""2026-12-21 owner: "show me current profile final build with Turnaround Tuesday DE40 (G10, YELLOW) results on ftmo and all let's try it".
CUR = BEST1STEP-20261221-DONCHIAN-12EA (stream S_3WG of Best 1-Step Add Donchian 2026-12-21; its guarded challenge / funded results are reused). CURTT = CUR + the Turnaround Tuesday DE40
lane exactly as built in Best 1-Step Core 7 Plus 2026-12-21 (native G10_MAIN, 1R = 1% of the entry price = ~0.5x notional at 0.5%, NO stop in the rules: the engine gets a nominal
stop at -1% for sizing only; real losses reached -5.2R; Monday -> Tuesday, never over a weekend). Full 0.5% (owner rule). DE30 spec as Core 7 Plus.
Engine, window (2020-01-01 -> 2026-12-15), seeds and guard as Best 1-Step USDJPY Replace 2026-12-21. A live guarded build would need a stop (guard refuses positions without SL).
Run from AAA EAs/EA store: uv run --with numpy --with pandas --with matplotlib python "<this>" stream | sims | table"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; DON = B / 'Best 1-Step Add Donchian 2026-12-21'; C7 = B / 'Best 1-Step Core 7 Plus 2026-12-21'
def load(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
Y = load('sym', B / 'Best 1-Step By Symbol 2026-12-21/study.py'); REP = Y.M; DE_SPEC = dict(contract=1, leverage=15, minimum=0.07, step=0.01, maximum=300)
JOBS = [('fu', 'CURTT'), ('ch', 'CURTT'), ('ch', 'CURTTNG'), ('ch', 'CURNG')]


def stream():
    base = json.loads((DON / 'INPUTS-S_3WG.json').read_text(encoding='utf-8')); t0 = base['year_begin_epoch']
    tt = [c for c in json.loads((C7 / 'INPUTS-C7TT.json').read_text(encoding='utf-8'))['candidates'] if c['ea'] == 'turnaround-tuesday-de40' and c['op'] >= t0]
    x = sorted(base['candidates'] + tt, key=lambda c: (c['op'], c['ea'])); out = dict(CUR=Y.stats(base['candidates'])[0], CURTT=Y.stats(x)[0], TT=Y.stats(tt)[0])
    import numpy as np
    _, _, _, dc = Y.stats(base['candidates']); _, _, _, dt = Y.stats(tt); ds = sorted(set(dc) | set(dt)); out['daily_corr_tt_vs_profile'] = round(float(np.corrcoef([dc.get(d, 0) for d in ds], [dt.get(d, 0) for d in ds])[0, 1]), 3)
    for n, v in (('CURTT', x), ('CURTTNG', x), ('CURNG', base['candidates'])): (H / f'INPUTS-{n}.json').write_text(json.dumps(dict(base, candidates=v, _note=base['_note'] + f'; {n}'), separators=(',', ':')), encoding='utf-8')
    (H / 'STREAMS.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); [print(k, json.dumps({q: w for q, w in out[k].items() if q != 'by_ea'})) for k in ('CUR', 'TT', 'CURTT')]; print('corr', out['daily_corr_tt_vs_profile'])


def job(j):
    kind, name = j; SM = REP.load('s13', REP.S13 / 'sims.py'); SM.H = H; SM.SIM_START, SM.END, SM.SEG = REP.START, REP.END, REP.SEG; SM.STREAM[name] = name
    g, S, F1 = SM.engines(name); prev = S.T.splan_for

    def splan_for(window):
        plan = prev(window); plan['risk']['specs'].setdefault('DE30', dict(DE_SPEC)); return plan
    S.T.splan_for = splan_for
    if kind == 'ch': F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return j


def table():
    S = json.loads((H / 'STREAMS.json').read_text()); out = {}
    for k, d, n in (('CUR', DON, 'S_3WG'), ('CURTT', H, 'CURTT')):
        m = json.loads((d / f'F1P-{n}-0.50.json').read_text()); f = json.loads((d / f'F1F-{n}-0.50-REINSTALL.json').read_text()); g = json.loads((H / f'F1P-{k}NG-0.50.json').read_text())
        out[k] = dict(S[k], challenge={q: m['mc'][q] for q in ('pass_30', 'pass_60', 'pass_90', 'pass_180', 'breach', 'median_days')}, hist={q: (m['hist'][q]['pass_180'], m['hist'][q]['breach']) for q in ('dev', 'val', 'oos', 'all')},
                      funded={q: f['mc'][q] for q in ('monthly_income_while_alive_median', 'income_total_median', 'income_total_mean', 'ended_by_12m', 'ended_by_36m', 'first_payout_day_median', 'first_payout_median')},
                      no_guard={q: g['mc'][q] for q in ('pass_60', 'pass_180', 'breach', 'median_days')})
        print(k, json.dumps({q: v for q, v in out[k].items() if q not in ('by_ea', 'years')}))
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    if sys.argv[1] == 'stream': stream(); sys.exit()
    if sys.argv[1] == 'table': table(); sys.exit()
    todo = [j for j in JOBS if not REP.out_file(j).exists()]; print('todo', todo, flush=True)
    with ProcessPoolExecutor(4) as ex:
        for j in ex.map(job, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
