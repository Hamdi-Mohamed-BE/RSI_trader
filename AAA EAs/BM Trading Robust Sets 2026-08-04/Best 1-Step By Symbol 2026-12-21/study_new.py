"""2026-12-21 owner: "for gold add the new EAs / for usdjpy add the new EAs too and let's see" (follow-up of study.py, fixed before any run).
  GOLDN = Gold only + XAU ATR Candle Breakout (weekend flat applied); Donchian is already in Gold only.     UJN = USDJPY only + G7 Range Breakout NYC + G8 Daily Range Breakout.   New EAs at the full 0.5%.
  GOLDH / UJH = the same with the new EAs at HALF risk (G7 / G8 are almost the same trade, daily corr 0.72, and the merged EA was built at half per slot; ATR did best at half risk in the full profile).
Existing lanes only (no new backtests); engine, window, seeds and guard as study.py. *NG = full-risk versions without the guard (challenge only).
Run from AAA EAs/EA store: uv run --with numpy --with pandas --with matplotlib python "<this>" stream | sims [workers] | table"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('sym', H / 'study.py'); Y = importlib.util.module_from_spec(s); s.loader.exec_module(Y); M = Y.M
VAR = {'GOLDN': ('GOLD', 1), 'UJN': ('UJ', 1), 'GOLDH': ('GOLD', 2), 'UJH': ('UJ', 2)}
FULL = ('GOLDN', 'UJN')   # owner 2026-12-21: "use the version always with full risk" - the half-risk versions were never simulated
JOBS = [('fu', k) for k in FULL] + [('ch', k) for k in FULL] + [('ch', 'GOLDNNG'), ('ch', 'UJNNG')]


def stream():
    base = {k: json.loads((H / f'INPUTS-{k}.json').read_text(encoding='utf-8')) for k in ('GOLD', 'UJ')}
    atr = json.loads((B / 'Best 1-Step Add ATR Candle 2026-12-21/INPUTS-ADD.json').read_text(encoding='utf-8'))['candidates']; g78 = json.loads((Y.REP / 'INPUTS-RMF.json').read_text(encoding='utf-8'))['candidates']
    new = {'GOLD': [c for c in atr if 'atr' in c['ea'].lower()], 'UJ': [c for c in g78 if c['ea'] in ('usdjpy-breakout-nyc', 'usdjpy-breakout-daily')]}
    print({k: sorted({(c['ea'], c['symbol']) for c in v}) for k, v in new.items()}); assert len({c['ea'] for c in new['GOLD']}) == 1 and len({c['ea'] for c in new['UJ']}) == 2; out = {}; cur = {}
    for k in ('GOLD', 'UJ'): out[k], *q = Y.stats(base[k]['candidates']); cur[k] = q[:2]
    for k, (b, half) in VAR.items():
        x = sorted(base[b]['candidates'] + [dict(c, unit_risk=c['unit_risk'] * half) for c in new[b]], key=lambda c: (c['op'], c['ea'])); out[k], *q = Y.stats(x); cur[k] = q[:2]; print(k, json.dumps(out[k]))
        for n in (k, k + 'NG') if half == 1 else (k,): (H / f'INPUTS-{n}.json').write_text(json.dumps(dict(base[b], candidates=x, _note=base[b]['_note'] + f'; {k}'), separators=(',', ':')), encoding='utf-8')
    (H / 'STREAMS_NEW.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt  # noqa: E702
    f, ax = plt.subplots(2, 1, figsize=(11, 9.5), sharex=True)
    for a, (t, ks) in zip(ax, (('Gold', ('GOLD', 'GOLDN', 'GOLDH')), ('USDJPY', ('UJ', 'UJN', 'UJH')))):
        lab = ('without new EAs', '+ ATR Candle, full risk' if t == 'Gold' else '+ G7 + G8, full risk', '+ ATR Candle, half risk' if t == 'Gold' else '+ G7 + G8, half risk')
        for k, l, c in zip(ks, lab, ('#777777', '#2a62c9', '#d97a00')): a.plot(*cur[k], color=c, lw=1.8, label=f"{l}: {out[k]['total_r']:+.0f}R, PF {out[k]['pf']}, worst drop {out[k]['closed_dd_r']}R")
        a.set_title(f'{t} profile: cumulative R (1R = 0.5% risk), 2020 to 15 Dec 2026, no account rules', loc='left', fontsize=11); a.legend(frameon=False); a.set_ylabel('Cumulative R'); a.axhline(0, color='#555', lw=.6); a.grid(alpha=.25, axis='y'); [a.spines[z].set_visible(False) for z in ('top', 'right')]
    f.tight_layout(); f.savefig(H / 'NEW_EAS.png', dpi=120)


def table():
    S = json.loads((H / 'STREAMS_NEW.json').read_text()); out = {}
    for k in ('GOLD', 'GOLDN', 'UJ', 'UJN'):
        p = H / f'F1P-{k}-0.50.json'; f = H / f'F1F-{k}-0.50-REINSTALL.json'; g = H / f'F1P-{k}NG-0.50.json'; row = dict(S[k])
        if p.exists(): m = json.loads(p.read_text()); row['challenge'] = {q: m['mc'][q] for q in ('pass_30', 'pass_60', 'pass_90', 'pass_180', 'breach', 'median_days')}; row['hist'] = {q: (m['hist'][q]['pass_180'], m['hist'][q]['breach']) for q in ('dev', 'val', 'oos', 'all')}
        if f.exists(): z = json.loads(f.read_text())['mc']; row['funded'] = {q: z[q] for q in ('monthly_income_while_alive_median', 'income_total_median', 'income_total_mean', 'ended_by_12m', 'ended_by_36m', 'first_payout_day_median', 'first_payout_median')}
        if g.exists(): z = json.loads(g.read_text())['mc']; row['no_guard'] = {q: z[q] for q in ('pass_60', 'pass_180', 'breach', 'median_days')}
        out[k] = row; print(k, json.dumps({q: v for q, v in row.items() if q not in ('years', 'by_ea')}))
    (H / 'RESULTS_NEW.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


def run(j): return M.job(j)


if __name__ == '__main__':
    if sys.argv[1] == 'stream': stream(); sys.exit()
    if sys.argv[1] == 'table': table(); sys.exit()
    todo = [j for j in JOBS if not M.out_file(j).exists()]; print('todo', todo, flush=True)
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 9) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
