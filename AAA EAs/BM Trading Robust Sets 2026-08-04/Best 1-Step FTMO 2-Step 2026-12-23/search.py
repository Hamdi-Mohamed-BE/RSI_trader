"""Guard search on development starts (PLAN.md). python search.py -> SEARCH.json"""
import itertools, json, time, numpy as np
from numba import njit, prange
from engine import load, run, H, MAXP
from datetime import date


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
            a[x] = tot; b[x] = 1.0 if u > 0 or u < -1 else 0.0
    return a, b


def idx(E, dd): return (dd - date(2020, 1, 1)).days


def grids():
    ch = [(r, Ld, Dr, Oc, B, Hc, 0.0, Tg, 0.0) for r, Ld, Dr, Oc, B, Hc, Tg in itertools.product((.005, .0075, .01, .0125), (0, .02, .03, .04), (0, .03, .04), (0, .025, .04), (0, .02), (0, .035, .045), (0, 1))]
    fu = [(r, Ld, Dr, Oc, B, Hc, Hf, 0.0, 0.0) for r, Ld, Dr, Oc, B, Hc, Hf in itertools.product((.0025, .0035, .005, .0075, .01), (0, .02, .03, .04), (0, .03, .04), (0, .025, .04), (0, .02), (0, .035, .045), (0, .01))]
    return np.array(ch), np.array(fu)


def ch_stats(a, b):
    n = len(a); p = b[a == 1]
    return dict(pass_60=round(100 * float((p <= 60).sum()) / n, 1), pass_90=round(100 * float((p <= 90).sum()) / n, 1), pass_180=round(100 * float((p <= 180).sum()) / n, 1),
                pass_365=round(100 * len(p) / n, 1), lost=round(100 * float((a == 2).sum()) / n, 1), median_days=float(np.median(p)) if len(p) else None)


def main():
    t0 = time.time(); E = load(); first = np.searchsorted(E['day'], np.arange(E['nd'] + 1)); args = (E['day'], E['occ'], E['kind'], E['val'], E['ntr'], first)
    CH, FU = grids(); out = {}
    st = np.arange(idx(E, date(2020, 1, 1)), idx(E, date(2023, 12, 31)) + 1, 2)
    a, b = batch(*args, st, 365, 0, CH); a = a.reshape(len(CH), -1); b = b.reshape(len(CH), -1)
    rows = [dict(p=list(map(float, CH[c])), **ch_stats(a[c], b[c])) for c in range(len(CH))]
    out['challenge'] = rows; print('challenge done', round(time.time() - t0), flush=True)
    sf = np.arange(idx(E, date(2020, 1, 1)), idx(E, date(2022, 12, 31)) + 1, 3)
    a, b = batch(*args, sf, 365, 1, FU); a = a.reshape(len(FU), -1); b = b.reshape(len(FU), -1)
    out['funded'] = [dict(p=list(map(float, FU[c])), median_1y=round(float(np.median(a[c])) * 1e5, 0), mean_1y=round(float(a[c].mean()) * 1e5, 0),
                          breach_1y=round(100 * float(b[c].mean()), 1)) for c in range(len(FU))]
    print('funded done', round(time.time() - t0), flush=True)
    (H / 'SEARCH.json').write_text(json.dumps(out), encoding='utf-8')


if __name__ == '__main__': main()
