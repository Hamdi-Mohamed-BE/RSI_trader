"""After the frozen validation pick: OOS once, all windows + years for raw / finalists, walk-forward over all configs (pre-OOS), MC, 2x cost, random-entry control (pick). -> STAGE6.json"""
import json, sys
from datetime import datetime, timezone
import numpy as np
import search as S
sys.path.insert(0, str(S.H.parents[1] / 'Calyx Research Pipeline')); import robustness as RB  # noqa: E402
Z = np.load(S.H / 'ledgers.npz'); LED = {tuple(k): r for k, r in zip(Z['keys'], Z['R'])}; SR = json.loads((S.H / 'SEARCH.json').read_text())
V = {'raw': S.RAW, **{f'finalist{i + 1}': f['cfg'] for i, f in enumerate(SR['finalists'])}}
WIN = ['all', 'dev', 'val', 'oos', 'last12m'] + [str(y) for y in range(2020, 2027)]
out = {n: {w: S.metrics(LED[S.key(c)], w) for w in WIN} for n, c in V.items()}
ep = np.array([datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp() for d in S.DAYS]); pre = S.DAYS < S.W['oos'][0]
led = {str(k): [(float(ep[i]), float(np.nansum(r[i]))) for i in range(len(r)) if pre[i] and not np.isnan(r[i]).all()] for k, r in LED.items()}
nb = {str(k): [str(S.key(n)) for n in S.neighbours(list(k)) if S.key(n) in LED] for k in LED}
folds = RB.rolling_folds(int(datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp()), int(datetime(2024, 12, 19, tzinfo=timezone.utc).timestamp()))
wf = RB.walk_forward(led, nb, folds); out['walk_forward'] = dict(verdict=wf['verdict'], p=wf['blind']['p_value'], chained=wf['chained'], configs=len(LED))
pk = LED[S.key(SR['pick'])]; x = pk.ravel(); x = x[~np.isnan(x)]
mc = RB.three_monte_carlo(list(pk[~np.isnan(pk)])); out['mc'] = dict(resample_red=mc['resample']['red_pct'], randomize_red=mc['randomize']['both']['red_pct'], real_dd=mc['real']['max_drawdown'],
                                                                    dd_worse_than_pct=mc['reshuffle']['real_drawdown_worse_than_pct'])
cost = 0.625 * (100 / 1) / 100 * 0 + 0.0  # commission already inside; spread is inside the bid / ask fills -> stress = add the average round-trip spread + commission again
E = S.E; spr = np.nanmedian(E['G'][:, 150:540, 4] - E['G'][:, 150:540, 0], 1); px = E['G'][:, 150, 0]
per_day_cost = (spr / (0.01 * px)) + 0.625 * (100 / px) / 100 * 100 / 100
costs = []; vals = []
for i in range(len(pk)):
    for v in pk[i]:
        if not np.isnan(v): vals.append(float(v)); costs.append(float(per_day_cost[i]))
out['cost_stress'] = {k: v for k, v in RB.cost_stress(vals, costs).items() if k != 'rule'}
dd = {}
for i in range(len(pk)):
    if not np.isnan(pk[i]).all(): dd[S.DAYS[i]] = float(np.nansum(pk[i]))
top = sorted(dd.values(), reverse=True); out['without_best_5_days'] = round(sum(top) - sum(top[:5]), 1); out['without_best_10_days'] = round(sum(top) - sum(top[:10]), 1)
(S.H / 'STAGE6.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
for n in V: print(n, {w: (out[n][w]['trades'], out[n][w]['R'], out[n][w]['PF'], out[n][w]['dd']) for w in ('all', 'dev', 'val', 'oos', 'last12m')}, '| years', [out[n][str(y)]['R'] for y in range(2020, 2027)])
print('walk-forward', out['walk_forward']); print('mc', out['mc']); print('cost', out['cost_stress']['multiples'], out['cost_stress'].get('verdict')); print('w/o best 5/10', out['without_best_5_days'], out['without_best_10_days'])
