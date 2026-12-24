"""Addendum 1 funded re-search (3-year objective). python search_fu3.py -> SEARCH_FU3.json"""
import itertools, json, time, numpy as np
from engine import load, H
from search import batch, idx
from datetime import date
from numba import njit, prange
from engine import run


@njit(parallel=True, cache=True)
def batch3(day, occ, kind, val, ntr, first, starts, horizon, P):
    n = P.shape[0] * len(starts); a = np.zeros(n); b = np.zeros(n)
    for x in prange(n):
        c = x // len(starts); s = starts[x % len(starts)]; op = np.zeros((60, 2))
        u, v = run(day, occ, kind, val, ntr, first[s], s, horizon, 1, P[c], op)
        tot = 0.0
        for q in range(v): tot += op[q, 1]
        a[x] = tot; b[x] = 1.0 if u < -1 else 0.0
    return a, b


def main():
    t0 = time.time(); E = load(); first = np.searchsorted(E['day'], np.arange(E['nd'] + 1))
    FU = np.array([(r, Ld, Dr, Oc, B, Hc, Hf, 0.0, 0.0) for r, Ld, Dr, Oc, B, Hc, Hf in itertools.product((.0025, .003, .0035, .004, .005, .0075), (0, .02, .03, .04), (0, .03, .04), (0, .025, .04), (0, .02), (0, .035, .045), (0, .01))])
    sf = np.arange(idx(E, date(2020, 1, 1)), idx(E, date(2022, 12, 31)) + 1, 3)
    a, b = batch3(E['day'], E['occ'], E['kind'], E['val'], E['ntr'], first, sf, 1096, FU); a = a.reshape(len(FU), -1); b = b.reshape(len(FU), -1)
    rows = [dict(p=list(map(float, FU[c])), median_3y=round(float(np.median(a[c])) * 1e5), mean_3y=round(float(a[c].mean()) * 1e5), lost_36m=round(100 * float(b[c].mean()), 1)) for c in range(len(FU))]
    (H / 'SEARCH_FU3.json').write_text(json.dumps(rows), encoding='utf-8'); print('done', round(time.time() - t0))


if __name__ == '__main__': main()
