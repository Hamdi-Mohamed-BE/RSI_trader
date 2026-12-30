"""Guard search per (profile, firm), Three Profiles search.py objective. python search.py [PROFILE,...] -> SEARCH.json"""
import json, sys, time
from datetime import date
import numpy as np
from numba import njit, prange
from common import FIRMS, PROFILES, H, grids, nrules, stream
from firm_engine import load, run
@njit(parallel=True, cache=True)
def batch(day, occ, kind, val, ntr, first, starts, horizon, mode, P):
    n = P.shape[0] * len(starts); a = np.zeros(n); b = np.zeros(n)
    for x in prange(n):
        c = x // len(starts); s = starts[x % len(starts)]; op = np.zeros((60, 2))
        u, v = run(day, occ, kind, val, ntr, first[s], s, horizon, mode, P[c], op)
        if mode == 0: a[x] = u; b[x] = v
        else:
            tot = 0.0
            for q in range(v): tot += op[q, 1]
            a[x] = tot; b[x] = 1.0 if u < -1 else 0.0
    return a, b
def idx(dd): return (dd - date(2020, 1, 1)).days
if __name__ == '__main__':
    t0 = time.time(); fp = H / 'SEARCH.json'; out = json.loads(fp.read_text()) if fp.exists() else {}
    sc = np.arange(idx(date(2020, 1, 1)), idx(date(2023, 12, 31)) + 1, 2); sf = np.arange(idx(date(2020, 1, 1)), idx(date(2022, 12, 31)) + 1, 3)
    for prof in (sys.argv[1].split(',') if len(sys.argv) > 1 else PROFILES):
        for firm in FIRMS:
            key = f'{prof}|{firm}'
            if key in out: continue
            E = load(stream(prof, firm)); first = np.searchsorted(E['day'], np.arange(E['nd'] + 1)); A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr'], first)
            CH, FU = grids(firm)
            a, b = batch(*A, sc, 365, 0, CH); a = a.reshape(len(CH), -1); b = b.reshape(len(CH), -1); ch = []
            for c in range(len(CH)):
                p = b[c][a[c] == 1]; ch.append(dict(p=list(map(float, CH[c])), pass_180=round(100 * float((p <= 180).sum()) / a.shape[1], 2), lost=round(100 * float((a[c] == 2).mean()), 1),
                                                    median_days=float(np.median(p)) if len(p) else 999.0))
            best = max(x['pass_180'] for x in ch); pick = min([x for x in ch if x['pass_180'] >= best - 0.1], key=lambda x: (x['median_days'], nrules(x['p'])))
            a, b = batch(*A, sf, 1096, 1, FU); a = a.reshape(len(FU), -1) * FIRMS[firm]['size']; b = b.reshape(len(FU), -1); fu = []
            for c in range(len(FU)): fu.append(dict(p=list(map(float, FU[c])), median_3y=round(float(np.median(a[c]))), lost_36m=round(100 * float(b[c].mean()), 1)))
            best = max(x['median_3y'] for x in fu); pf = min([x for x in fu if x['median_3y'] >= best - 500 * FIRMS[firm]['size'] / 1e5], key=lambda x: (x['lost_36m'], nrules(x['p'])))
            out[key] = dict(challenge_pick=pick, challenge_none=next(x for x in ch if nrules(x['p']) == 0), funded_pick=pf, funded_none=next(x for x in fu if nrules(x['p']) == 0))
            fp.write_text(json.dumps(out, indent=1)); print(key, 'ch', {k: v for k, v in pick.items() if k != 'p'}, '| fu', {k: v for k, v in pf.items() if k != 'p'}, round(time.time() - t0), flush=True)
