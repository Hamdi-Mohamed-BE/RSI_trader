"""2026-12-23 Addendum 2 fix: a level already passed at the bar OPEN fills at the open in every path leg (was: at the level in the second leg).
Numba engine for the Larry Williams breakout search (PLAN.md). run(C) -> R[C, D, 2] (net R per trade slot, NaN = none). 1R = 1% of entry price."""
from pathlib import Path
import numpy as np
from numba import njit, prange
H = Path(__file__).resolve().parent; NQ = H.parent / 'NQ Box Optimization 2026-12-23'
COM = 0.625


def load():
    z = np.load(NQ / 'grid.npz'); G = z['G']; D = len(G); rth = G[:, 150:540]
    rh = np.nanmax(rth[:, :, 1], 1); rl = np.nanmin(rth[:, :, 2], 1)
    rc = np.array([r[~np.isnan(r[:, 3]), 3][-1] if (~np.isnan(r[:, 3])).any() else np.nan for r in rth])
    rg = rh - rl; tr = np.r_[rg[0], np.maximum.reduce([rg[1:], abs(rh[1:] - rc[:-1]), abs(rl[1:] - rc[:-1])])]
    sma = lambda x, n: np.r_[np.full(n - 1, np.nan), np.convolve(x, np.ones(n) / n, 'valid')]  # noqa: E731
    prev = lambda x: np.r_[np.nan, x[:-1]]  # noqa: E731
    base = np.stack([prev(rg), prev(sma(tr, 14)), prev(sma(rg, 3))], 1)                       # known before today's open
    med20 = np.array([np.nanmedian(rg[max(0, i - 20):i]) if i >= 20 else np.nan for i in range(D)])
    nr = np.where(np.isnan(med20), 0, np.sign(med20 - prev(rg)))                               # +1 = narrow prior day
    return dict(G=G, F=z['F'], early=z['early'], dow=z['dow'], dtr=z['dtr'], vol=z['vol'], base=base, prevc=prev(rc), nr=nr, days=z['days'])


@njit(cache=True)
def run_one(G, F, early, dow, dtr, vol, base, prevc, nr, c, out):
    D = G.shape[0]
    k, bs, anc, st0, last, sm, smul, tg, mg, tm, ex, dr, rev, flt = c[0], int(c[1]), int(c[2]), int(c[3]), int(c[4]), int(c[5]), c[6], c[7], int(c[8]), c[9], int(c[10]), int(c[11]), int(c[12]), int(c[13])
    for i in range(1, D):
        out[i, 0] = np.nan; out[i, 1] = np.nan
        rg = base[i, bs]
        if not (rg > 0): continue
        if flt == 4 and dow[i] == 0: continue
        if flt == 5 and dow[i] == 4: continue
        if flt == 2 and vol[i] <= 0: continue
        if flt == 3 and vol[i] >= 0: continue
        if flt == 7 and nr[i] <= 0: continue
        if flt == 8 and nr[i] >= 0: continue
        op = G[i, 150, 0]
        if np.isnan(op): continue
        a = op if anc == 0 else prevc[i]
        if np.isnan(a): continue
        bl = a + k * rg; sl = a - k * rg
        exi = ex; lst = last
        if early[i] == 1:
            if exi > 359: exi = 359
            if lst > 359: lst = 359
        pos = 0; entry = 0.0; stop = 0.0; tgt = 0.0; slot = 0; fav = 0.0; used_b = False; used_s = False; done = False
        for j in range(150 + st0, exi + 1):
            if np.isnan(G[i, j, 0]): continue
            bo, bh, bl_, bc, ao, ah, al, ac = G[i, j, 0], G[i, j, 1], G[i, j, 2], G[i, j, 3], G[i, j, 4], G[i, j, 5], G[i, j, 6], G[i, j, 7]
            if j == exi:
                if pos != 0:
                    px = bo if pos > 0 else ao
                    out[i, slot] = pos * (px - entry) / (0.01 * entry) - COM * (100.0 / entry) / 100.0; pos = 0
                break
            # path: bearish bar O-H-L-C, bullish O-L-H-C (MT5 OHLC generator)
            up_first = bc < bo
            for leg in range(2):
                hi_leg = (leg == 0) == up_first
                # position management at this extreme
                if pos != 0:
                    if pos > 0 and not hi_leg:
                        if sm > 0 and bl_ <= stop:
                            px = min(stop, bo)
                            out[i, slot] = (px - entry) / (0.01 * entry) - COM * (100.0 / entry) / 100.0; pos = 0; slot += 1; done = rev == 0
                    elif pos > 0 and hi_leg:
                        if tg > 0 and bh >= tgt:
                            out[i, slot] = (max(tgt, bo) - entry) / (0.01 * entry) - COM * (100.0 / entry) / 100.0; pos = 0; slot += 1; done = True
                        else:
                            f = bh - entry
                            if f > fav: fav = f
                    elif pos < 0 and hi_leg:
                        if sm > 0 and ah >= stop:
                            px = max(stop, ao)
                            out[i, slot] = (entry - px) / (0.01 * entry) - COM * (100.0 / entry) / 100.0; pos = 0; slot += 1; done = rev == 0
                    elif pos < 0 and not hi_leg:
                        if tg > 0 and al <= tgt:
                            out[i, slot] = (entry - min(tgt, ao)) / (0.01 * entry) - COM * (100.0 / entry) / 100.0; pos = 0; slot += 1; done = True
                        else:
                            f = entry - al
                            if f > fav: fav = f
                    if pos != 0 and mg > 0 and fav >= 0.5 * rg:
                        if mg == 1: ns = entry
                        else: ns = (entry + fav - (0.5 if mg == 2 else 1.0) * rg) if pos > 0 else (entry - fav + (0.5 if mg == 2 else 1.0) * rg)
                        if pos > 0 and (sm == 0 or ns > stop): stop = ns; sm = max(sm, 9)
                        if pos < 0 and (sm == 0 or ns < stop): stop = ns; sm = max(sm, 9)
                if done or slot > 1 or j > lst: continue
                # entries
                side = 0; px = 0.0
                if hi_leg and not used_b and pos <= 0 and dr != 2 and ah >= bl:
                    side = 1; px = max(bl, ao); used_b = True
                elif (not hi_leg) and not used_s and pos >= 0 and dr != 1 and bl_ <= sl:
                    side = -1; px = min(sl, bo); used_s = True
                if side == 0: continue
                if pos != 0:
                    if rev == 0: continue
                    out[i, slot] = pos * (px - entry) / (0.01 * entry) - COM * (100.0 / entry) / 100.0; pos = 0; slot += 1
                    if slot > 1: done = True; continue
                elif rev == 0 and slot > 0: continue
                ok = True
                if flt == 1 and dtr[i] != side: ok = False
                if flt == 6 and F[i, j, 0] != side: ok = False
                if flt == 9 and F[i, j, 1] != side: ok = False
                if not ok:
                    if rev == 0: done = True
                    continue
                if rev == 0: used_b = True; used_s = True
                pos = side; entry = px; fav = 0.0; sm = int(c[5])
                stop = (sl if side > 0 else bl) if sm == 1 else (entry - side * smul * rg if sm == 2 else 0.0)
                tgt = entry + side * tg * rg
        if pos != 0 and slot < 2:
            out[i, slot] = np.nan


@njit(parallel=True, cache=True)
def run_many(G, F, early, dow, dtr, vol, base, prevc, nr, C):
    R = np.full((C.shape[0], G.shape[0], 2), np.nan)
    for q in prange(C.shape[0]):
        run_one(G, F, early, dow, dtr, vol, base, prevc, nr, C[q], R[q])
    return R


def run(E, C): return run_many(E['G'], E['F'], E['early'], E['dow'], E['dtr'], E['vol'], E['base'], E['prevc'], E['nr'], np.asarray(C, dtype=np.float64))


#      k   base anchor start last stopmode stopmul tgt mgmt trail exit dir rev filter
RAW = [0.5, 0, 0, 0, 539, 0, 0, 0, 0, 0, 539, 0, 0, 0]
