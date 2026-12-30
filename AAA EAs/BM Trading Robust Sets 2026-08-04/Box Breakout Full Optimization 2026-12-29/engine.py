"""Numba engine for both box breakouts (PLAN.md). Config vector float64[NP]:
 0 box start col  1 box end col  2 signal TF minutes  3 entry (0 close -> next open, 1 stop at the edge, 2 retest limit)  4 last signal col
 5 stop mode (0 box other side, 1 box middle, 2 M5 ATR x k, 3 % of price)  6 stop k  7 target R (0 none)  8 break-even at +xR (0 none)
 9 trail type (0 none, 1 R, 2 daily ATR, 3 M15 ATR chandelier, 4 EMA)  10 trail k (EMA: feature index 4..10)  11 trail start R  12 exit col
 13 direction (0 both, 1 long, 2 short)  14 15m SMA50/200 filter (0/1)  15 trend2 (0 none, 1 H1 EMA50/200, 2 daily trend)
 16 extra (0 none, 3 vol high, 4 vol low, 5 box small, 6 box large, 7 skip |gap| > 0.5 ATR, 8 skip Monday, 9 skip Friday)  17 trades a day (1 / 2)
 18 box index (boxr / boxm column)  19 commission (price units)  20 early-close exit cap col (-1 none)"""
import numpy as np
from numba import njit, prange
from pathlib import Path
H = Path(__file__).resolve().parent; NP = 21


def load(name):
    z = np.load(H / f'grid_{name}.npz'); return {k: z[k] for k in z.files}


@njit(cache=True)
def nxt(G, i, k, n):
    while k < n and np.isnan(G[i, k, 0]): k += 1
    return k


@njit(cache=True)
def manage(G, F, datr_i, i, k, side, entry, sl, tp, ex, c, risk, first):
    n = G.shape[1]; be = c[8]; tt = int(c[9]); tk = c[10]; ts = c[11]; ext = entry; best = 0.0
    while k < n:
        if np.isnan(G[i, k, 0]): k += 1; first = 0; continue
        if k >= ex: return (G[i, k, 0] if side > 0 else G[i, k, 4]), k
        if side > 0:
            o, h, l = G[i, k, 0], G[i, k, 1], G[i, k, 2]
            if first != 1 and l <= sl: return (sl if first == 2 else min(o, sl)), k
            if first == 0 and tp > 0 and h >= tp: return max(o, tp), k
            if first != 1: ext = max(ext, h)
        else:
            o, h, l = G[i, k, 4], G[i, k, 5], G[i, k, 6]
            if first != 1 and h >= sl: return (sl if first == 2 else max(o, sl)), k
            if first == 0 and tp > 0 and l <= tp: return min(o, tp), k
            if first != 1: ext = min(ext, l)
        first = 0; fav = side * (ext - entry); best = max(best, fav)
        if be > 0 and best >= be * risk:
            sl = max(sl, entry) if side > 0 else min(sl, entry)
        if tt > 0 and best >= ts * risk:
            cand = np.nan
            if tt == 1: cand = ext - side * tk * risk
            elif tt == 2: cand = ext - side * tk * datr_i
            elif tt == 3: cand = ext - side * tk * F[i, min(k + 1, n - 1), 3]
            else:
                ev = F[i, min(k + 1, n - 1), int(tk)]; px = G[i, k, 3] if side > 0 else G[i, k, 7]
                if not np.isnan(ev) and side * (px - ev) > 0: cand = ev
            if not np.isnan(cand): sl = max(sl, cand) if side > 0 else min(sl, cand)
        k += 1
    j = n - 1
    while j > 0 and np.isnan(G[i, j, 3]): j -= 1
    return (G[i, j, 3] if side > 0 else G[i, j, 7]), j


@njit(cache=True)
def day(G, F, early, dow, datr, dtr, vol, gap, boxr, boxm, i, c, oR, oG, oE, oS, oX):
    n = G.shape[1]; bs = int(c[0]); bend = int(c[1]); tf = int(c[2]); ent = int(c[3]); ls = int(c[4]); sm = int(c[5]); sk = c[6]; tg = c[7]
    ex = int(c[12]); dr = int(c[13]); t15 = int(c[14]); tr2 = int(c[15]); fl = int(c[16]); mx = int(c[17]); bi = int(c[18]); com = c[19]; cap = int(c[20])
    if cap >= 0 and early[i] == 1 and ex > cap: ex = cap
    if ls > ex: ls = ex
    if fl == 8 and dow[i] == 0: return 0
    if fl == 9 and dow[i] == 4: return 0
    if fl == 3 and not (vol[i] > 0): return 0
    if fl == 4 and not (vol[i] < 0): return 0
    if fl == 5 and not (boxr[i, bi] <= boxm[i, bi]): return 0
    if fl == 6 and not (boxr[i, bi] >= boxm[i, bi]): return 0
    if fl == 7 and not (abs(gap[i]) <= 0.5): return 0
    if sm == 2 or int(c[9]) == 2:
        if np.isnan(datr[i]) and int(c[9]) == 2: return 0
    hi = -1e18; lo = 1e18; nb = 0
    for k in range(bs, bend):
        if not np.isnan(G[i, k, 1]): hi = max(hi, G[i, k, 1]); lo = min(lo, G[i, k, 2]); nb += 1
    if nb * 3 < (bend - bs) * 2 or not (hi > lo): return 0
    armB = True; armS = True
    if ent == 1:
        k = nxt(G, i, bend, n)
        if k < n:
            if G[i, k, 4] >= hi: armB = False
            if G[i, k, 0] <= lo: armS = False
    nt = 0; k0 = bend
    while nt < mx:
        side = 0; ei = -1; entry = 0.0; first = 0
        if ent == 1:
            k = k0
            while k < ls:
                if not np.isnan(G[i, k, 0]):
                    up = armB and G[i, k, 5] >= hi; dn = armS and G[i, k, 2] <= lo
                    if up and dn:
                        if G[i, k, 3] > G[i, k, 0]: up = False
                        else: dn = False
                    if up:
                        side = 1; ei = k; entry = max(G[i, k, 4], hi); first = 1 if G[i, k, 3] > G[i, k, 0] else 2; break
                    if dn:
                        side = -1; ei = k; entry = min(G[i, k, 0], lo); first = 2 if G[i, k, 3] > G[i, k, 0] else 1; break
                k += 1
        else:
            kc = bend + tf
            while kc <= ls:
                if kc - tf >= k0:
                    j = kc - 1
                    while j >= kc - tf and np.isnan(G[i, j, 3]): j -= 1
                    if j >= kc - tf:
                        cl = G[i, j, 3]
                        if cl > hi or cl < lo:
                            side = 1 if cl > hi else -1; ei = nxt(G, i, j + 1, n); break
                kc += tf
            if side != 0 and ent == 2 and ei < n:
                lvl = hi if side > 0 else lo; k = ei; ei = -1
                while k < ls + 60 and k < ex and k < n:
                    if not np.isnan(G[i, k, 0]):
                        if side > 0 and G[i, k, 6] <= lvl: ei = k; entry = min(G[i, k, 4], lvl); first = 2; break
                        if side < 0 and G[i, k, 1] >= lvl: ei = k; entry = max(G[i, k, 0], lvl); first = 2; break
                    k += 1
                if ei < 0: return nt
            elif side != 0 and ei < n:
                entry = G[i, ei, 4] if side > 0 else G[i, ei, 0]
        if side == 0 or ei < 0 or ei >= n or ei >= ex: return nt
        ok = True
        if dr == 1 and side < 0: ok = False
        if dr == 2 and side > 0: ok = False
        if t15 == 1 and F[i, ei, 0] != side: ok = False
        if tr2 == 1 and F[i, ei, 1] != side: ok = False
        if tr2 == 2 and dtr[i] != side: ok = False
        if ok:
            if sm == 0: sl = lo if side > 0 else hi
            elif sm == 1: sl = (hi + lo) / 2
            elif sm == 2: sl = entry - side * sk * F[i, ei, 2]
            else: sl = entry * (1.0 - side * sk / 100.0)
            risk = side * (entry - sl)
            if not (risk > 0): ok = False
        if not ok:
            if mx == 1 or ent == 1: return nt
            k0 = ei + 1; continue
        tp = entry + side * tg * risk if tg > 0 else 0.0
        xp, xk = manage(G, F, datr[i], i, ei, side, entry, sl, tp, ex, c, risk, first)
        g = side * (xp - entry); oR[nt] = (g - com) / risk; oG[nt] = g / risk; oE[nt] = ei; oS[nt] = side; oX[nt] = xk; nt += 1
        k0 = xk + 1
        if ent == 1: armB = True; armS = True
        if k0 >= ls: break
    return nt


@njit(parallel=True, cache=True)
def run_many(G, F, early, dow, datr, dtr, vol, gap, boxr, boxm, C):
    D = G.shape[0]; R = np.full((C.shape[0], D, 2), np.nan); E = np.full((C.shape[0], D, 2), -1.0); S = np.zeros((C.shape[0], D, 2)); X = np.full((C.shape[0], D, 2), -1.0)
    for x in prange(C.shape[0] * D):
        c = x // D; i = x % D; oR = np.zeros(2); oG = np.zeros(2); oE = np.zeros(2); oS = np.zeros(2); oX = np.zeros(2)
        k = day(G, F, early, dow, datr, dtr, vol, gap, boxr, boxm, i, C[c], oR, oG, oE, oS, oX)
        for q in range(k): R[c, i, q] = oR[q]; E[c, i, q] = oE[q]; S[c, i, q] = oS[q]; X[c, i, q] = oX[q]
    return R, E, S, X


@njit(parallel=True, cache=True)
def stats_many(G, F, early, dow, datr, dtr, vol, gap, boxr, boxm, C, d0, d1):
    """per config over days d0..d1-1: trades, R, gross win, gross loss, closed DD (R)"""
    out = np.zeros((C.shape[0], 5))
    for c in prange(C.shape[0]):
        eq = 0.0; pk = 0.0; dd = 0.0; nt = 0; sr = 0.0; gw = 0.0; gl = 0.0
        oR = np.zeros(2); oG = np.zeros(2); oE = np.zeros(2); oS = np.zeros(2); oX = np.zeros(2)
        for i in range(d0, d1):
            k = day(G, F, early, dow, datr, dtr, vol, gap, boxr, boxm, i, C[c], oR, oG, oE, oS, oX)
            for q in range(k):
                r = oR[q]; nt += 1; sr += r; eq += r
                if r > 0: gw += r
                else: gl -= r
                if eq > pk: pk = eq
                if pk - eq > dd: dd = pk - eq
        out[c, 0] = nt; out[c, 1] = sr; out[c, 2] = gw; out[c, 3] = gl; out[c, 4] = dd
    return out


def args(g): return (g['G'], g['F'], g['early'], g['dow'], g['datr'], g['dtr'], g['vol'], g['gap'], g['boxr'], g['boxm'])


# raw versions (PLAN.md)
NQ_RAW = np.array([120, 150, 5, 0, 210, 0, 0, 3, 0, 0, 0, 0, 540, 0, 0, 0, 0, 1, 2, 0.0, 360], float)
NQ_RAW_TR = NQ_RAW.copy(); NQ_RAW_TR[14] = 1
# deployed B2 (2026-12-23 finalist): box 08:30, M5 close -> next open, signals to 10:00, stop box middle, 6R, no management, exit 16:00, long only, 15m trend ON
NQ_B2 = np.array([90, 150, 5, 0, 180, 1, 0, 6, 0, 0, 0, 0, 540, 1, 1, 0, 0, 1, 1, 0.0, 360], float)
GOLD_RAW = np.array([185, 365, 5, 1, 1135, 3, 1.0, 0, 0, 0, 0, 0, 1135, 0, 0, 0, 0, 1, 14, 0.06, -1], float)
