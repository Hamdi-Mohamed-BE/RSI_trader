"""Robustness checks on idea C (BTC prior-day high/low breakout, ideas.py pdhl, unchanged rules) - pipeline stage 4/6 checks:
three-way Monte Carlo (full + one-year horizon), cost stress (spread + commission x2 / x3), best-day / top-5-day dependence,
random-entry control (200 copies, same side / time of day / stop / hold on random days, M15 FTMO BTC bars, cost = real average cost),
long vs short and windows. -> ROBUST_C.json"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[1] / 'Calyx Research Pipeline'))
import ideas, robustness as rb
UTC = timezone.utc
tr = ideas.pdhl(); print('trades', len(tr), 'R', round(sum(q[2] for q in tr), 1), flush=True)
vals = [q[2] for q in tr]; costs = [q[3] + q[7] for q in tr]
out = dict(idea='C prior-day high/low breakout', trades=len(tr), R=round(sum(vals), 1),
           windows={k: ideas.stats(tr, *w) for k, w in ideas.W.items()})
yr_trades = len([q for q in tr if q[0] >= ideas.ep('2025-12-26')])
out['mc_full'] = rb.three_monte_carlo(vals)
out['mc_1y'] = rb.three_monte_carlo(vals, horizon=round(len(vals) / ((tr[-1][0] - tr[0][0]) / 86400 / 365.25)))
out['cost_stress'] = rb.cost_stress(vals, costs)
led = [dict(net=q[2], close_time=datetime.fromtimestamp(q[1], UTC).isoformat()) for q in tr]
out['dependence'] = rb.dependence(led, value='net')
for nm, sd in (('long', 1), ('short', -1)):
    v = np.array([q[2] for q in tr if q[4] == sd]); out[nm] = dict(trades=len(v), R=round(float(v.sum()), 1), PF=round(float(v[v > 0].sum() / -v[v < 0].sum()), 2))
# random entry on M15 bars
T, O, Hh, L, C = ideas.T, ideas.O, ideas.Hh, ideas.L, ideas.C
k = T // 900; f = np.r_[True, k[1:] != k[:-1]]; idx = np.flatnonzero(f); e = np.r_[idx[1:], len(T)]
bars = list(zip((k[f] * 900).tolist(), O[idx].tolist(), np.maximum.reduceat(Hh, idx).tolist(), np.minimum.reduceat(L, idx).tolist(), C[e - 1].tolist()))
rt = [dict(open_epoch=q[0], side=q[4], stop=q[5], target=q[6], hold_seconds=q[1] - q[0], r=q[2]) for q in tr]
out['random_entry'] = rb.random_entry_control(rt, bars, copies=200, cost_r=float(np.mean(costs)))
print(json.dumps({k: out[k] for k in ('cost_stress', 'dependence', 'random_entry', 'long', 'short')}, default=str)[:3000])
print('MC full red', out['mc_full']['resample']['red_pct'], out['mc_full']['randomize']['both']['red_pct'], 'reshuffle', out['mc_full']['reshuffle']['real_drawdown_worse_than_pct'])
print('MC 1y red', out['mc_1y']['resample']['red_pct'], out['mc_1y']['randomize']['both']['red_pct'])
(H / 'ROBUST_C.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
