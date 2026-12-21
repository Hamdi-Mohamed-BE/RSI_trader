"""Validation + stage 5/6 for stage M (PLAN.md Addendum 1/1b). Reads DB_M.json (search_m.py) and native/M/results.json.
Order: validation of the finalists (picks the winner by the frozen rule) -> walk-forward over the pre-OOS history -> OOS once ->
three-way Monte Carlo + cost stress on the winner. Writes VALIDATION.json."""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline'))
import robustness as RB
import search_m as M
from search import stats, eligible, WIN

d = json.loads((H / 'DB_M.json').read_text()); st = json.loads((H / 'STAGE_M.json').read_text())
for r in d.values():
    nb = [d[str(tuple(n))]['dev']['R'] > 0 for n in M.neighbours(tuple(r['g'])) if str(tuple(n)) in d]; r['plateau'] = sum(nb) / len(nb) if nb else 0.0
b0, b0off = d[str(M.B0M)], d[str(M.B0M_OFF)]
fin = [d[str(tuple(f['g']))] for f in st['finalists']]
W = lambda r, w: stats(r['trades'], w)
out = dict(baseline=dict(label=b0['label'], dev=W(b0, 'dev'), val=W(b0, 'val')), baseline_di_off=dict(label=b0off['label'], dev=W(b0off, 'dev'), val=W(b0off, 'val')),
           finalists=[dict(g=r['g'], label=r['label'], plateau=r['plateau'], dev=W(r, 'dev'), val=W(r, 'val')) for r in fin])
bv = W(b0, 'val')
ok = [f for f in out['finalists'] if f['val']['R'] > 0 and f['val']['R'] >= bv['R'] and f['val']['score'] >= bv['score']]
def changes(g): return sum(int(a != b) for a, b in zip(g, M.B0M))                  # Addendum 2.2: simplicity tie-break
best = max((f['val']['score'] for f in ok), default=None)
near = [f for f in ok if f['val']['score'] >= 0.9 * best] if ok else []
win = min(near, key=lambda f: (changes(f['g']), -f['val']['score'])) if near else None
out['decision'] = ('WINNER ' + win['label']) if win else 'REJECTED_AT_VALIDATION (keep production)'
f = lambda s: f"n {s['n']:4d} {s['pm']:5.1f}/m {s['pd']:.2f}/d R {s['R']:+7.1f} PF {s['PF']:.2f} win {s['win']:4.1f} DD {s['dd']:5.1f} R/DD {s['score']:5.2f}"
print('VALIDATION 2023-12-15 -> 2024-12-15')
for lab, x in [('B0 (DI ON)', out['baseline']), ('B0 DI OFF', out['baseline_di_off'])] + [(r['label'], r) for r in out['finalists']]:
    print(f"  {lab[:80]:80s} dev {f(x['dev'])}\n  {'':80s} val {f(x['val'])}")
print('DECISION:', out['decision'])

# walk-forward over the whole stage-M grid, pre-OOS history only (2019-07-16 -> 2024-12-15)
oos0 = WIN['oos'][0]
led = {str(tuple(r['g'])): [(t['op'], t['R']) for t in r['trades'] if t['op'] < oos0] for r in d.values()}
nbs = {k: [str(tuple(n)) for n in M.neighbours(tuple(d[k]['g']))] for k in d}
folds = RB.rolling_folds(int(WIN['dev'][0]), int(oos0))
wf = RB.walk_forward(led, nbs, folds); wf['folds'] = [dict(x, choice=d[x['choice']]['label'] if x['choice'] else None) for x in wf['folds']]
out['walk_forward'] = wf; print('WALK-FORWARD', wf['verdict'], wf['chained'], wf['blind'])

gates = {}
if win:
    w = d[str(tuple(win['g']))]
    sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline')); import calyx_pipeline as CP
    days = np.arange(np.datetime64(datetime.fromtimestamp(WIN['dev'][0], timezone.utc).date()), np.datetime64(datetime.fromtimestamp(WIN['dev'][1], timezone.utc).date()))
    days = [x for x in days if np.is_busday(x)]; dr = {}
    for t in w['trades']:
        if t['op'] < WIN['dev'][1]: k = np.datetime64(datetime.fromtimestamp(t['op'], timezone.utc).date()); dr[k] = dr.get(k, 0.0) + t['R']
    dsr = CP.sharpe_statistics([dr.get(x, 0.0) for x in days], 3680, 252.0); out['deflated_sharpe'] = dsr
    yr = {}
    for lab, a, b_ in (('2019-H2', '2019-07-16', '2020-01-01'), ('2020', '2020-01-01', '2021-01-01'), ('2021', '2021-01-01', '2022-01-01'), ('2022', '2022-01-01', '2023-01-01'),
                       ('2023', '2023-01-01', '2024-01-01'), ('2024', '2024-01-01', '2024-12-15')):
        A, Bb = datetime.fromisoformat(a).replace(tzinfo=timezone.utc).timestamp(), datetime.fromisoformat(b_).replace(tzinfo=timezone.utc).timestamp()
        yr[lab] = dict(winner=sum(t['R'] for t in w['trades'] if A <= t['op'] < Bb), baseline=sum(t['R'] for t in b0['trades'] if A <= t['op'] < Bb))
    out['years_pre_oos'] = yr
    gates.update(validation=True, walk_forward=wf['verdict'] == 'PASS', deflated_sharpe=dsr['deflated_sharpe_pct'] >= 95.0,
                 year_consistency=sum(v['winner'] >= v['baseline'] for v in yr.values()) >= 4)
    out['oos'] = dict(winner=W(w, 'oos'), baseline=W(b0, 'oos'), baseline_di_off=W(b0off, 'oos'))
    print('OOS 2024-12-15 -> 2026-12-15 (viewed once)'); [print('  ', k, f(v)) for k, v in out['oos'].items()]
    allw = (WIN['dev'][0], WIN['oos'][1]); WIN['all'] = allw
    out['all'] = dict(winner=stats(w['trades'], 'all'), baseline=stats(b0['trades'], 'all'), baseline_di_off=stats(b0off['trades'], 'all'))
    r_all = [t['R'] for t in sorted(w['trades'], key=lambda t: t['cl'])]
    out['monte_carlo'] = RB.three_monte_carlo(r_all)
    nat = {r['index']: r for r in json.loads((H / 'native/M/results.json').read_text())}
    idx = [str(tuple(g)) for g in M.GRID if str(tuple(g)) in d]
    todo = [g for g in M.GRID]   # batch order = GRID order (search_m.run ran the whole grid in one batch)
    wi = todo.index(tuple(win['g'])); tr = sorted(nat[wi]['trades'], key=lambda t: t['cl'])
    assert abs(sum(t['R'] for t in tr) - sum(r_all)) < 1e-6
    out['cost_stress'] = RB.cost_stress([t['R'] for t in tr], [t['gross_R'] - t['R'] for t in tr])
    o, ob = out['oos']['winner'], out['oos']['baseline']
    gates.update(oos=o['R'] > 0 and o['score'] >= ob['score'], monte_carlo=out['monte_carlo']['resample']['red_pct'] <= 5.0 and out['monte_carlo']['randomize']['both']['red_pct'] <= 10.0,   # policy three_way_monte_carlo
                 cost_stress=out['cost_stress']['verdict'] == 'PASS')
    print('MC resample red', out['monte_carlo']['resample']['red_pct'], 'randomize red', out['monte_carlo']['randomize']['both']['red_pct']); print('COST', out['cost_stress'])
    print('DSR', round(dsr['deflated_sharpe_pct'], 1), 'YEARS', {k: (round(v['winner'], 1), round(v['baseline'], 1)) for k, v in yr.items()})
out['gates'] = gates; out['all_gates_before_native_and_profile'] = bool(gates) and all(gates.values()); print('GATES', gates)
(H / 'VALIDATION.json').write_text(json.dumps(out, indent=1, default=str))
