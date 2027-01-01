"""PLAN.md search: pass A (structure), pass B (exit grid on raw + top-20 structures), selection, walk-forward. -> SEARCH.json / SELECT.json"""
import itertools, json, sys, time
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import engine as E
ANCH = [0, 8, 13]; RNG = [12, 24, 48]; LIVE = [4, 8, 12, 20]; EXIT = [8, 12, 16, 23]
PAIRS = [(l, x) for l in LIVE for x in EXIT if x >= l and (l != 20 or x == 23)]
SIDE = [0, 1, -1]; DAYS = [0, 1, 2]; FILT = [0, 1, 2, 3]
SL = [(0, 0), (1, 0), (2, .25), (2, .5), (2, 1), (2, 1.5), (2, 2), (3, .25), (3, .5), (3, 1), (3, 1.5), (3, 2)]
TP = [0, .5, .75, 1, 1.5, 2, 3, 4, 6]; BE = [0, .5, 1]; STARTS = [0, .5, 1]
FAM = {1: [.5, 1, 1.5], 2: [.25, .5, 1], 3: [1, 2, 3], 4: list(range(7))}
TR = [(0, 0, 0)] + [(t, vi, si) for si in range(3) for t in (1, 2, 3, 4) for vi in range(len(FAM[t]))]
RAW_A = (0, 1, PAIRS.index((20, 23)), 0, 0, 0); RAW_B = (0, 0, 0, 0)


def row(a, b):
    an, rg, pr, sd, dy, fl = a; sl, tp, be, tr = b; l, x = PAIRS[pr]; t, vi, si = TR[tr]
    return [ANCH[an], RNG[rg], l, x, SIDE[sd], DAYS[dy], FILT[fl], SL[sl][0], SL[sl][1], TP[tp], BE[be], t, FAM[t][vi] if t else 0, STARTS[si] if t else 0]


def nb_a(a):
    an, rg, pr, sd, dy, fl = a; out = []
    for i, n in ((0, 3), (1, 3)):
        for d in (-1, 1):
            if 0 <= a[i] + d < n: b = list(a); b[i] += d; out.append(tuple(b))
    l, x = PAIRS[pr]
    for l2, x2 in ((LIVE[LIVE.index(l) + d], x) for d in (-1, 1) if 0 <= LIVE.index(l) + d < 4):
        if (l2, x) in PAIRS: b = list(a); b[2] = PAIRS.index((l2, x)); out.append(tuple(b))
    for d in (-1, 1):
        j = EXIT.index(x) + d
        if 0 <= j < 4 and (l, EXIT[j]) in PAIRS: b = list(a); b[2] = PAIRS.index((l, EXIT[j])); out.append(tuple(b))
    for i, n in ((3, 3), (4, 3), (5, 4)):
        for v in range(n):
            if v != a[i]: b = list(a); b[i] = v; out.append(tuple(b))
    return out


def nb_b(b):
    sl, tp, be, tr = b; out = []
    f, v = SL[sl]
    for j, (f2, v2) in enumerate(SL):
        if j == sl: continue
        if (f <= 1 and f2 <= 1) or (f == f2 and abs(SL.index((f2, v2)) - sl) == 1): out.append((j, tp, be, tr))
    for d in (-1, 1):
        if 0 <= tp + d < len(TP): out.append((sl, tp + d, be, tr))
        if 0 <= be + d < len(BE): out.append((sl, tp, be + d, tr))
    t, vi, si = TR[tr]
    if t:
        for d in (-1, 1):
            if 0 <= vi + d < len(FAM[t]): out.append((sl, tp, be, TR.index((t, vi + d, si))))
            if 0 <= si + d < 3: out.append((sl, tp, be, TR.index((t, vi, si + d))))
    return out


def summarise(g):
    w = {}
    for k, name in enumerate(('dev', 'val', 'oos', 'all')):
        n, R, gw, gl, dd = g[k]; w[name] = dict(trades=int(n), R=round(R, 2), PF=round(gw / gl, 3) if gl else None, dd=round(dd, 2), RDD=round(R / dd, 3) if dd > 0 else None)
    return w


def select(keys, G, nbf, raw_val_rdd, label):
    idx = {k: i for i, k in enumerate(keys)}; dev = G[:, 0]
    elig = [i for i in range(len(keys)) if dev[i, 0] >= 200 and dev[i, 4] > 0]
    elig.sort(key=lambda i: -dev[i, 1] / dev[i, 4]); fin = []; checked = 0
    for i in elig:
        nb = [idx[n] for n in nbf(keys[i]) if n in idx]; checked += 1
        if not nb: continue
        pl = sum(1 for j in nb if dev[j, 1] > 0) / len(nb)
        if pl >= 0.70: fin.append(dict(key=list(keys[i]) if not isinstance(keys[i][0], tuple) else [list(x) for x in keys[i]], i=i, plateau=round(pl, 3), **summarise(G[i])))
        if len(fin) == 3: break
    for f in fin:
        v = f['val']; f['val_pass'] = bool(v['R'] > 0 and v['RDD'] is not None and v['RDD'] >= raw_val_rdd)
    ok = [f for f in fin if f['val_pass']]; pick = max(ok, key=lambda f: f['val']['RDD']) if ok else None
    print(label, 'eligible', len(elig), 'checked', checked, 'finalists', [(f['dev']['R'], f['dev']['RDD'], f['plateau'], f['val']['R'], f['val']['RDD']) for f in fin], 'pick', bool(pick), flush=True)
    return dict(eligible=len(elig), finalists=fin, pick=pick, decision='PICK' if pick else 'NO_IMPROVEMENT')


if __name__ == '__main__':
    t0 = time.time()
    A = list(itertools.product(range(3), range(3), range(len(PAIRS)), range(3), range(3), range(4)))
    GA = E.run_grid([row(a, RAW_B) for a in A]); print('pass A', len(A), round(time.time() - t0), 's', flush=True)
    raw = summarise(GA[A.index(RAW_A)]); raw_val_rdd = raw['val']['RDD']; print('raw', raw, flush=True)
    selA = select(A, GA, nb_a, raw_val_rdd, 'A')
    elig = [i for i in range(len(A)) if GA[i, 0, 0] >= 200 and GA[i, 0, 4] > 0]; elig.sort(key=lambda i: -GA[i, 0, 1] / GA[i, 0, 4])
    structs = [RAW_A] + [A[i] for i in elig if A[i] != RAW_A][:20]
    Bx = list(itertools.product(range(len(SL)), range(len(TP)), range(len(BE)), range(len(TR))))
    keys = [(s, b) for s in structs for b in Bx]
    GB = np.zeros((len(keys), 4, 5)); step = 50000
    for k in range(0, len(keys), step):
        GB[k:k + step] = E.run_grid([row(s, b) for s, b in keys[k:k + step]]); print('pass B', k + step, round(time.time() - t0), 's', flush=True)
    sset = set(structs)
    def nbf(key):
        s, b = key; return [(s, nb) for nb in nb_b(b)] + [(ns, b) for ns in nb_a(s) if ns in sset]
    selB = select(keys, GB, nbf, raw_val_rdd, 'B')
    np.save(H / 'GB.npy', GB); json.dump(dict(structs=[list(s) for s in structs]), open(H / 'KEYS.json', 'w'))
    top = sorted([i for i in range(len(keys)) if GB[i, 0, 0] >= 200 and GB[i, 0, 4] > 0], key=lambda i: -GB[i, 0, 1] / GB[i, 0, 4])[:30]
    out = dict(raw=raw, passA=dict(settings=len(A), select=selA, top20_structures=[dict(key=list(A[i]), row=row(A[i], RAW_B), **summarise(GA[i])) for i in elig[:20]]),
               passB=dict(settings=len(keys), select=selB, top30_dev=[dict(key=[list(keys[i][0]), list(keys[i][1])], row=row(*keys[i]), **summarise(GB[i])) for i in top]),
               seconds=round(time.time() - t0))
    for sel in (selA, selB):
        for f in sel['finalists']: f['row'] = row(tuple(f['key']), RAW_B) if sel is selA else row(tuple(f['key'][0]), tuple(f['key'][1]))
    (H / 'SEARCH.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8'); print('done', out['seconds'], 's')
