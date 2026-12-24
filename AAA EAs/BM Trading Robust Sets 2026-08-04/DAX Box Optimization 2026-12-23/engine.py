"""Numba engine for the DAX box search (PLAN.md). Config vector:
[0 box_start, 1 box_len, 2 sig_mode (0 fixed M15 close, 1 first M15 close, 2 first M5 close), 3 sig_time (fixed close / last signal), 4 trend (0 off, 1 EMA10, 2 EMA20, 3 EMA50),
 5 skip_dow (-1 none, 0 Mon .. 4 Fri), 6 stop_mode (0 ATR, 1 box opposite, 2 box middle), 7 stop_mul, 8 target_R (0 none), 9 mgmt (0 none, 1 breakeven, 2 ATR trail),
 10 mgmt_trigger_R, 11 trail_mul (x ATR), 12 exit_min, 13 dir (0 both, 1 long, 2 short)]  - all times in Frankfurt minutes of the day."""
from pathlib import Path
import numpy as np
from numba import njit, prange
H = Path(__file__).resolve().parent
RAW = [540, 60, 0, 660, 2, 1, 0, 7.0, 0, 0, 0, 0, 1020, 0]
COM, TV = 0.623, 1.10


def load():
    z = np.load(H / 'grid.npz'); return dict(G=z['G'], A=z['A'], TR=z['TR'], DOW=z['DOW'], days=z['days'], L0=int(z['L0']))


@njit(cache=True)
def blk_close(G, d, a, b):
    for q in range(b - 1, a - 1, -1):
        if not np.isnan(G[d, q, 3]): return G[d, q, 3]
    return np.nan


@njit(cache=True)
def one(G, A, TR, DOW, L0, c, d):
    bs = int(c[0]) - L0; be = bs + int(c[1])
    if DOW[d] == int(c[5]): return np.nan
    hi = -1e18; lo = 1e18; nb = 0
    for q in range(bs, be):
        if not np.isnan(G[d, q, 0]):
            hi = max(hi, G[d, q, 1]); lo = min(lo, G[d, q, 2]); nb += 1
    if nb < int(c[1]) * 0.8: return np.nan
    mode = int(c[2]); st = int(c[3]) - L0; dr = 0; ent = -1
    if st - (15 if mode == 0 else 0) < be or int(c[12]) <= int(c[3]): return np.nan   # signal before the box ends / exit before the signal = invalid
    if mode == 0:
        cl = blk_close(G, d, st - 15, st)
        if np.isnan(cl): return np.nan
        if cl > hi: dr = 1
        elif cl < lo: dr = -1
        ent = st
    else:
        step = 15 if mode == 1 else 5; q = be
        while q + step <= st:
            cl = blk_close(G, d, q, q + step)
            if not np.isnan(cl):
                if cl > hi: dr = 1; ent = q + step; break
                if cl < lo: dr = -1; ent = q + step; break
            q += step
    if dr == 0: return np.nan
    if (int(c[13]) == 1 and dr < 0) or (int(c[13]) == 2 and dr > 0): return np.nan
    tf = int(c[4])
    if tf > 0 and TR[d, tf - 1] != dr: return np.nan
    ex = int(c[12]) - L0; NM = G.shape[1]; e0 = -1
    for q in range(ent, min(ent + 15, ex)):
        if not np.isnan(G[d, q, 0]): e0 = q; break
    if e0 < 0: return np.nan
    o = G[d, e0, 0]; sp = G[d, e0, 4]; atr = A[d, e0]
    if np.isnan(atr) or atr <= 0: return np.nan
    entry = o + sp if dr > 0 else o
    sm = int(c[6])
    if sm == 0: dist = c[7] * atr
    elif sm == 1: dist = (entry - lo) if dr > 0 else (hi - entry)
    else: dist = (entry - 0.5 * (hi + lo)) if dr > 0 else (0.5 * (hi + lo) - entry)
    if dist <= 0: return np.nan
    stop = entry - dr * dist; tp = entry + dr * c[8] * dist if c[8] > 0 else np.nan
    mg = int(c[9]); trig = c[10] * dist; trail = c[11] * atr; best = entry; armed = False
    exitp = np.nan
    for q in range(e0, NM):
        if np.isnan(G[d, q, 0]): continue
        bo, bh, bl, bc, bsp = G[d, q, 0], G[d, q, 1], G[d, q, 2], G[d, q, 3], G[d, q, 4]
        adj = 0.0 if dr > 0 else bsp                      # long exits on bid, short exits on ask
        if q >= ex: exitp = bo + adj; break
        po = bo + adj
        if q > e0 or True:
            if dr > 0 and po <= stop: exitp = po; break
            if dr < 0 and po >= stop: exitp = po; break
            if not np.isnan(tp) and ((dr > 0 and po >= tp) or (dr < 0 and po <= tp)): exitp = po; break
        if bc < bo: legs = (bh, bl)
        else: legs = (bl, bh)
        hit = False
        for lv in legs:
            p = lv + adj
            if dr > 0:
                if p <= stop: exitp = stop; hit = True; break
                if not np.isnan(tp) and p >= tp: exitp = tp; hit = True; break
            else:
                if p >= stop: exitp = stop; hit = True; break
                if not np.isnan(tp) and p <= tp: exitp = tp; hit = True; break
        if hit: break
        fav = (bh - entry) if dr > 0 else (entry - (bl + bsp))
        if mg > 0 and fav >= trig: armed = True
        if armed:
            if mg == 1: stop = max(stop, entry) if dr > 0 else min(stop, entry)
            elif mg == 2:
                if dr > 0: best = max(best, bh); stop = max(stop, best - trail)
                else:
                    best = min(best, bl + bsp) if best != entry else bl + bsp; stop = min(stop, best + trail)
        exitp = bc + adj
    if np.isnan(exitp): return np.nan
    return dr * (exitp - entry) / dist - COM / (dist * TV)


@njit(parallel=True, cache=True)
def run_nb(G, A, TR, DOW, L0, C):
    out = np.full((C.shape[0], G.shape[0]), np.nan)
    for i in prange(C.shape[0]):
        for d in range(G.shape[0]): out[i, d] = one(G, A, TR, DOW, L0, C[i], d)
    return out


def run(E, cfgs): return run_nb(E['G'], E['A'], E['TR'], E['DOW'], E['L0'], np.array(cfgs, dtype=np.float64))
