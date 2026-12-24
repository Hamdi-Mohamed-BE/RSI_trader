"""Numba engine for the NQ pre-market box (PLAN.md). Config vector (float64[16]):
 0 box start minute idx (07:00 = 0; 60 / 90 / 120 / 135)   1 signal TF minutes (1 / 5 / 15)   2 entry (0 close -> next open, 1 stop at edge, 2 retest limit)
 3 last signal idx (180 / 210 / 240 / 300)   4 stop mode (0 box other side, 1 box middle, 2 ATR)   5 stop ATR k   6 target R (0 = none)
 7 management (0 none, 1 breakeven +1R, 2 ATR trail)   8 trail k   9 trail start R   10 exit idx (300 / 420 / 540)   11 direction (0 both, 1 long, 2 short)
 12 15m SMA50/200 trend filter (0/1)   13 extra filter (0 none, 1 H1 EMA trend, 2 daily trend, 3 vol high, 4 vol low, 5 box small, 6 box large, 7 skip gap > 0.5 ATR,
 8 skip Monday, 9 skip Friday)   14 max trades a day (1 / 2)   15 box index (0..3)"""
import numpy as np
from numba import njit, prange
from pathlib import Path
H = Path(__file__).resolve().parent
COM = 0.62


def load():
    z = np.load(H / 'grid.npz'); return {k: z[k] for k in z.files}


@njit(cache=True)
def nxt(G, i, k):
    while k < 600 and np.isnan(G[i, k, 0]): k += 1
    return k


@njit(cache=True)
def manage(G, F, i, k, side, entry, sl, tp, ex_idx, mg, tk, ts, risk):
    ext = entry
    while k < 600:
        if np.isnan(G[i, k, 0]): k += 1; continue
        if k >= ex_idx: return (G[i, k, 0] if side > 0 else G[i, k, 4]), k
        if side > 0:
            o, h, l = G[i, k, 0], G[i, k, 1], G[i, k, 2]
            if l <= sl: return min(o, sl), k
            if tp > 0 and h >= tp: return max(o, tp), k
            ext = max(ext, h); fav = h - entry
        else:
            o, h, l = G[i, k, 4], G[i, k, 5], G[i, k, 6]
            if h >= sl: return max(o, sl), k
            if tp > 0 and l <= tp: return min(o, tp), k
            ext = min(ext, l); fav = entry - l
        if mg == 1 and fav >= risk:
            sl = max(sl, entry) if side > 0 else min(sl, entry)
        elif mg == 2 and fav >= ts * risk and not np.isnan(F[i, k, 2]):
            c = ext - side * tk * F[i, k, 2]
            sl = max(sl, c) if side > 0 else min(sl, c)
        k += 1
    # no bar left: close at the last bar close
    j = 599
    while j > 0 and np.isnan(G[i, j, 3]): j -= 1
    return (G[i, j, 3] if side > 0 else G[i, j, 7]), j


@njit(cache=True)
def day(G, F, early, dow, dtr, vol, gap, boxr, boxm, i, c, outR, outG, outT):
    bs = int(c[0]); tf = int(c[1]); ent = int(c[2]); ls = int(c[3]); sm = int(c[4]); sk = c[5]; tg = c[6]; mg = int(c[7]); tk = c[8]; tsr = c[9]
    ex_idx = int(c[10]); dr = int(c[11]); t15 = int(c[12]); fl = int(c[13]); mx = int(c[14]); bi = int(c[15])
    if early[i] == 1 and ex_idx > 360: ex_idx = 360
    if fl == 8 and dow[i] == 0: return 0
    if fl == 9 and dow[i] == 4: return 0
    if fl == 3 and vol[i] <= 0: return 0
    if fl == 4 and vol[i] >= 0: return 0
    if fl == 5 and not (boxr[i, bi] <= boxm[i, bi]): return 0
    if fl == 6 and not (boxr[i, bi] >= boxm[i, bi]): return 0
    if fl == 7 and not (abs(gap[i]) <= 0.5): return 0
    hi = -1e18; lo = 1e18; n = 0
    for k in range(bs, 150):
        if not np.isnan(G[i, k, 1]): hi = max(hi, G[i, k, 1]); lo = min(lo, G[i, k, 2]); n += 1
    if n * 3 < (150 - bs) * 2: return 0
    nt = 0; k0 = 150
    while nt < mx:
        side = 0; ei = -1; entry = 0.0
        if ent == 1:
            k = k0
            while k < ls:
                if not np.isnan(G[i, k, 0]):
                    if G[i, k, 5] >= hi and G[i, k, 6] <= lo: pass
                    elif G[i, k, 5] >= hi: side = 1; ei = k; entry = max(G[i, k, 4], hi); break
                    elif G[i, k, 2] <= lo: side = -1; ei = k; entry = min(G[i, k, 0], lo); break
                k += 1
        else:
            kc = 150 + tf
            while kc <= ls:
                if kc - tf >= k0:
                    j = kc - 1
                    while j >= kc - tf and np.isnan(G[i, j, 3]): j -= 1
                    if j >= kc - tf:
                        cl = G[i, j, 3]
                        if cl > hi or cl < lo:
                            side = 1 if cl > hi else -1; ei = nxt(G, i, j + 1); break
                kc += tf
            if side != 0 and ent == 2 and ei < 600:
                lvl = hi if side > 0 else lo; k = ei; ei = -1
                while k < ls + 60 and k < ex_idx:
                    if not np.isnan(G[i, k, 0]):
                        if side > 0 and G[i, k, 6] <= lvl: ei = k; entry = min(G[i, k, 4], lvl); break
                        if side < 0 and G[i, k, 1] >= lvl: ei = k; entry = max(G[i, k, 0], lvl); break
                    k += 1
                if ei < 0: return nt
            elif side != 0 and ei < 600:
                entry = G[i, ei, 4] if side > 0 else G[i, ei, 0]
        if side == 0 or ei < 0 or ei >= 600 or ei >= ex_idx: return nt
        ok = True
        if dr == 1 and side < 0: ok = False
        if dr == 2 and side > 0: ok = False
        if t15 == 1 and F[i, ei, 0] != side: ok = False
        if fl == 1 and F[i, ei, 1] != side: ok = False
        if fl == 2 and dtr[i] != side: ok = False
        if ok:
            if sm == 0: sl = lo if side > 0 else hi
            elif sm == 1: sl = (hi + lo) / 2
            else: sl = entry - side * sk * F[i, ei, 2]
            risk = side * (entry - sl)
            if not (risk > 0): ok = False
        if not ok:
            if mx == 1: return nt
            k0 = ei + 1; continue
        tp = entry + side * tg * risk if tg > 0 else 0.0
        ex, xk = manage(G, F, i, ei, side, entry, sl, tp, ex_idx, mg, tk, tsr, risk)
        g = side * (ex - entry); outR[nt] = (g - COM) / risk; outG[nt] = g / risk; outT[nt] = ei; nt += 1
        k0 = xk + 1
        if k0 >= ls: break
    return nt


@njit(parallel=True, cache=True)
def run_many(G, F, early, dow, dtr, vol, gap, boxr, boxm, C):
    D = G.shape[0]; R = np.full((C.shape[0], D, 2), np.nan); GR = np.full((C.shape[0], D, 2), np.nan)
    for x in prange(C.shape[0] * D):
        c = x // D; i = x % D; oR = np.zeros(2); oG = np.zeros(2); oT = np.zeros(2)
        n = day(G, F, early, dow, dtr, vol, gap, boxr, boxm, i, C[c], oR, oG, oT)
        for q in range(n): R[c, i, q] = oR[q]; GR[c, i, q] = oG[q]
    return R, GR


RAW = np.array([120, 5, 0, 210, 0, 0, 3, 0, 0, 0, 540, 0, 0, 0, 1, 2], float)
RAW_TR = RAW.copy(); RAW_TR[12] = 1
