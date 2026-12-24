"""Engine check: parity mode (fixed size, no guard, phases at day end) vs the daily-row engine (study.py RESULTS.json challenge_hist / funded_hist)."""
import json, statistics, numpy as np
from engine import load, run, H, MAXP
E = load(); day, occ, kind, val, ntr = E['day'], E['occ'], E['kind'], E['val'], E['ntr']
first = np.searchsorted(day, np.arange(E['nd'] + 1))
R = json.loads((H / 'RESULTS.json').read_text())
for r in (0.005, 0.0075, 0.01):
    p = np.array([r, 0, 0, 0, 0, 0, 0, 0, 1.0]); res = []
    for s in range(0, E['nd'] - 365): res.append(run(day, occ, kind, val, ntr, first[s], s, 365, 0, p, np.zeros((MAXP, 2))))
    pas = [dd for st, dd in res if st == 1]; n = len(res)
    print(f'{r:.4f} engine pass180 {100*sum(x<=180 for x in pas)/n:.1f} lost {100*sum(st==2 for st,_ in res)/n:.1f} median {statistics.median(pas)} | daily-row', {k: R[f'{r*100:g}%']['challenge_hist'][k] for k in ('pass_180', 'lost', 'median_days')})
    tot = []
    for s in range(0, E['nd'] - 365, 7):
        op = np.zeros((MAXP, 2)); b, n_ = run(day, occ, kind, val, ntr, first[s], s, 1096, 1, p, op); tot.append(op[:n_, 1].sum() * 1e5)
    print('   funded 3y median engine', round(float(np.median(tot))), 'daily-row', R[f'{r*100:g}%']['funded_hist_starts_with_1y_left']['total_3y_median'])
