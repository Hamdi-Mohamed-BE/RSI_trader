"""2026-12-21 owner: "study these profiles alone from the current profile / do each symbol EAs together alone as a stand alone profile / show me what we will have and start the full sim".
The current profile (BEST1STEP-20261221-DONCHIAN-12EA = stream S_3WG of Best 1-Step Add Donchian 2026-12-21) split by symbol, unchanged EAs and lanes, 0.5% per trade, nothing selected:
  GOLD = 5 XAUUSD EAs, NAS = 5 USTEC EAs, UJ = 2 USDJPY EAs; ALL (reference) = that study's S_3WG result.
Engine, window (2020-01-01 -> 2026-12-15), seeds and guard as Best 1-Step USDJPY Replace 2026-12-21: guarded FTMO 1-Step challenge, funded (REINSTALL), and the challenge without the guard (*NG).
Run from AAA EAs/EA store: uv run --with numpy --with pandas --with matplotlib python "<this>" stream | sims [workers] | table"""
import importlib.util, json, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; REP = B / 'Best 1-Step USDJPY Replace 2026-12-21'; DON = B / 'Best 1-Step Add Donchian 2026-12-21'
SYM = {'GOLD': 'XAUUSD', 'NAS': 'USTEC', 'UJ': 'USDJPY'}; EAS = {'GOLD': 5, 'NAS': 5, 'UJ': 2}
NAME = {'GOLD': 'Gold only', 'NAS': 'US100 only', 'UJ': 'USDJPY only', 'ALL': 'Full profile'}; COL = {'GOLD': '#c98500', 'NAS': '#2a62c9', 'UJ': '#2e9e5b', 'ALL': '#444444'}
s = importlib.util.spec_from_file_location('rep', REP / 'study.py'); M = importlib.util.module_from_spec(s); s.loader.exec_module(M); M.H = H
JOBS = [('fu', k) for k in SYM] + [('ch', k) for k in SYM] + [('ch', k + 'NG') for k in SYM]
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731


def stats(cs):
    mo = (datetime(2026, 12, 15) - datetime(2020, 1, 1)).days / 30.4375; cs = sorted(cs, key=lambda c: c['cl'] or 9e9); r = [R(c) for c in cs]; day = defaultdict(float); yr = defaultdict(float); ea = defaultdict(lambda: [0, 0.0]); cum = pk = dd = 0.0; xs, ys = [], []; run = streak = 0
    for c, v in zip(cs, r):
        cum += v; pk = max(pk, cum); dd = max(dd, pk - cum); d = datetime.fromtimestamp(c['cl'] or c['op'], timezone.utc); day[d.date()] += v; yr[d.year] += v; ea[c['ea']][0] += 1; ea[c['ea']][1] += v; xs.append(d); ys.append(cum); run = run + 1 if v < 0 else 0; streak = max(streak, run)
    ms = defaultdict(float)
    for x, v in zip(xs, r): ms[(x.year, x.month)] += v
    return dict(eas=len(ea), trades=len(cs), per_month=round(len(cs) / mo, 1), per_day=round(len(cs) / mo / 21.74, 2), total_r=round(sum(r), 1), r_month=round(sum(r) / mo, 1), pf=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 2),
                win=round(100 * sum(v > 0 for v in r) / len(r), 1), closed_dd_r=round(dd, 1), worst_day_r=round(min(day.values()), 2), losing_streak=streak, losing_months=round(100 * sum(v < 0 for v in ms.values()) / len(ms), 1),
                years={k: round(v, 1) for k, v in sorted(yr.items())}, by_ea={k: [n, round(v, 1)] for k, (n, v) in sorted(ea.items(), key=lambda t: -t[1][1])}), xs, ys, day


def stream():
    base = json.loads((DON / 'INPUTS-S_3WG.json').read_text(encoding='utf-8')); cs = base['candidates']; out = {}; cur = {}; days = {}; assert {c['symbol'] for c in cs} == set(SYM.values())
    for k in ('ALL', *SYM):
        x = cs if k == 'ALL' else [c for c in cs if c['symbol'] == SYM[k]]; out[k], *cur[k], days[k] = stats(x); assert k == 'ALL' or out[k]['eas'] == EAS[k]; print(k, json.dumps(out[k]))
        for n in () if k == 'ALL' else (k, k + 'NG'): (H / f'INPUTS-{n}.json').write_text(json.dumps(dict(base, candidates=x, _note=base['_note'] + f'; symbol profile {k}'), separators=(',', ':')), encoding='utf-8')
    assert sum(out[k]['trades'] for k in SYM) == out['ALL']['trades']
    import numpy as np
    alld = sorted(set().union(*[days[k] for k in SYM])); out['daily_corr'] = {f'{a}-{b}': round(float(np.corrcoef([days[a].get(d, 0) for d in alld], [days[b].get(d, 0) for d in alld])[0, 1]), 3) for a, b in (('GOLD', 'NAS'), ('GOLD', 'UJ'), ('NAS', 'UJ'))}; print(out['daily_corr'])
    (H / 'STREAMS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt  # noqa: E702
    f, (a, b) = plt.subplots(2, 1, figsize=(11, 9), gridspec_kw=dict(height_ratios=[3, 1.5]))
    for k in SYM:
        a.plot(*cur[k], color=COL[k], lw=1.8, label=f"{NAME[k]} ({out[k]['eas']} EAs): {out[k]['total_r']:+.0f}R, PF {out[k]['pf']}, worst drop {out[k]['closed_dd_r']}R")
    ys = list(range(2020, 2027))
    for i, k in enumerate(SYM):
        q = b.bar([y + (i - 1) * .27 for y in ys], [out[k]['years'].get(y, 0) for y in ys], .25, color=COL[k]); b.bar_label(q, fmt='%+.0f', fontsize=8, padding=2)
    a.set_title('Current profile split by symbol: cumulative R, each trade at the same 0.5% risk, 2020 to 15 Dec 2026, no account rules', loc='left', fontsize=11); a.legend(frameon=False); a.set_ylabel('Cumulative R'); b.set_ylabel('R per year'); b.margins(y=.15)
    for x in (a, b): x.axhline(0, color='#555', lw=.6); x.grid(alpha=.25, axis='y'); [x.spines[s].set_visible(False) for s in ('top', 'right')]
    f.tight_layout(); f.savefig(H / 'BY_SYMBOL.png', dpi=120)


def table():
    S = json.loads((H / 'STREAMS.json').read_text()); out = {}
    for k in ('ALL', *SYM):
        d, n = (DON, 'S_3WG') if k == 'ALL' else (H, k); m = json.loads((d / f'F1P-{n}-0.50.json').read_text()); f = d / f'F1F-{n}-0.50-REINSTALL.json'; g = H / f'F1P-{k}NG-0.50.json'
        row = dict(S[k], challenge={q: m['mc'][q] for q in ('pass_30', 'pass_60', 'pass_90', 'pass_180', 'breach', 'median_days')}, hist={q: (m['hist'][q]['pass_180'], m['hist'][q]['breach']) for q in ('dev', 'val', 'oos', 'all')})
        if f.exists(): z = json.loads(f.read_text())['mc']; row['funded'] = {q: z[q] for q in ('monthly_income_while_alive_median', 'income_total_median', 'income_total_mean', 'ended_by_12m', 'ended_by_36m', 'first_payout_day_median', 'first_payout_median')}
        if g.exists(): z = json.loads(g.read_text())['mc']; row['no_guard'] = {q: z[q] for q in ('pass_60', 'pass_180', 'breach', 'median_days')}
        out[k] = row; print(k, json.dumps({q: v for q, v in row.items() if q not in ('years', 'by_ea')}))
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


def run(j): return M.job(j)


if __name__ == '__main__':
    if sys.argv[1] == 'stream': stream(); sys.exit()
    if sys.argv[1] == 'table': table(); sys.exit()
    todo = [j for j in JOBS if not M.out_file(j).exists()]; print('todo', todo, flush=True)
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 9) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
