"""Walk-forward (Addendum 1 config set) + one OOS look for each track's pick; track A's OOS is a labelled DIAGNOSTIC (rejected at validation).
Usage: wf_oos.py -> FINAL.json"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Calyx Research Pipeline')); import robustness  # noqa: E402
import search as S
from engine import stats
H = Path(__file__).resolve().parent
ep = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
STD = {'6m': '2026-05-28', '1y': '2025-11-28', '3y': '2023-11-28', '5y': '2021-11-28'}
YEARS = [(str(y), (f'{y}-01-01' if y > 2019 else '2019-07-16', f'{y + 1}-01-01' if y < 2026 else '2026-11-28')) for y in range(2019, 2027)]
out = {}
for tr in ('B', 'A'):
    R = json.loads((H / f'SEARCH_{tr}.json').read_text(encoding='utf-8')); ev = S.Ev(tr)
    base = tuple(S.RAWIDX[d] for d in S.DIMS[tr]); fins = [tuple(f['cfg']) for f in R['finalists']]
    pick = tuple(R['pick_cfg']) if R['pick_cfg'] else fins[0]
    cfgs = set(fins); nbm = {}
    for f in fins:
        nb_ = S.neighbours(tr, f); cfgs.update(nb_); nbm[S.label(tr, f)] = [S.label(tr, n) for n in nb_]
    for c in list(cfgs):
        nbm.setdefault(S.label(tr, c), [S.label(tr, n) for n in S.neighbours(tr, c) if n in cfgs])
    led = {}
    for c in cfgs:
        x = ev.window(c, S.PRE); led[S.label(tr, c)] = list(zip(x['t'].tolist(), x['r'].tolist()))
    wf = robustness.walk_forward(led, nbm, robustness.rolling_folds(ep(S.PRE[0]), ep(S.PRE[1])), min_trades=30 if tr == 'A' else 15, blind_runs=2000)
    rows = {}
    for nm, c in (('raw', base), ('pick' if R['pick_cfg'] else 'finalist1_diagnostic', pick)):
        full = ev.full(c)
        rows[nm] = dict(label=S.label(tr, c), dev=ev.row(c, S.DEV), val=ev.row(c, S.VAL), oos=ev.row(c, S.OOS), all=stats(full, '2019-07-16', '2026-11-28'),
                        std={w: stats(full, a, '2026-11-28') for w, a in STD.items()}, years={y: stats(full, *v)['total_r'] for y, v in YEARS},
                        by_setup={s: round(float(full['r'][full['setup'] == k].sum()), 1) for s, k in (('swing', 0), ('mom', 1))})
    out[tr] = dict(verdict=R['verdict'], configs_evaluated=R['configs_evaluated'], wf_configs=len(cfgs), walk_forward={k: v for k, v in wf.items() if k not in ('blind_totals',)},
                   rows=rows, oos_pass=(rows.get('pick', {}).get('oos', {}).get('total_r', -1) > 0 and (rows.get('pick', {}).get('oos', {}).get('pf') or 0) >= 1.10) if R['pick_cfg'] else None)
    print(tr, R['verdict'], 'WF', wf.get('verdict'), json.dumps(wf.get('chained'))[:300], json.dumps(wf.get('blind'))[:200], flush=True)
    for nm, r in rows.items():
        print(' ', nm, r['label']); [print('   ', w, r[w]) for w in ('dev', 'val', 'oos', 'all')]; print('    std', {w: (x['trades'], x['total_r'], x['pf']) for w, x in r['std'].items()}); print('    years', r['years'], r['by_setup'])
(H / 'FINAL.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
