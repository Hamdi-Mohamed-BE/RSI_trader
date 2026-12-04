"""Twin Continuation replay engine (PLAN.md). Exness USTEC M1 bid bars (+ bar spread) -> swing / momentum candidates -> numba exit + position pass.
Data (read-only export, reused): ../Index IBS Frequency Raw 2026-12-03/bars/USTEC_m1.npy (t, o, h, l, c, tick volume, spread points). Server = UTC.
Run with: uv run --with numba python <script>   (from AAA EAs/EA store)

Parameters are one flat dict (see RAW). Candidate generation is cached per signal-key, exits are recomputed per configuration."""
from __future__ import annotations
import json
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
import numpy as np
import numba as nb

H = Path(__file__).resolve().parent
BARS = H.parent / 'Index IBS Frequency Raw 2026-12-03' / 'bars' / 'USTEC_m1.npy'
POINT = 0.01
COMM_PTS = 0.63          # commission per lot round trip in price points ($ per lot / $1 per point), from the native BOTH ledger (Exness USTEC)
SPREAD_FLOOR = 0.0       # price points; calibrated (calib.py) and frozen before the search

RAW = dict(
    pos_rule='single',                                        # single | independent
    swing=True, sw_block=6, sw_width=3, sw_stop='swing', sw_stop_v=0.0, sw_target='atr', sw_target_v=2.0,
    sw_mgmt='none', sw_mgmt_a=0.0, sw_mgmt_b=0.0, sw_live='raw', sw_exit=945, sw_range=2.0, sw_dir=0, sw_filter='none',
    mom=True, mo_tf=10, mo_th=100.0, mo_win=(520, 570), mo_stop='pts', mo_stop_v=75.0, mo_target='none', mo_target_v=0.0,
    mo_mgmt='none', mo_mgmt_a=0.0, mo_mgmt_b=0.0, mo_exit=890, mo_dir=0, mo_filter='none', mo_max=1,
)
LIVE = {'raw': (930, 1020, 'excl'), 'rth': (510, 930, 'incl'), 'night': (510, 1020, 'excl'), 'last12': (720, 1020, 'excl'), 'last14': (840, 1020, 'excl')}


def _nth_sun(y, m, n):
    d = datetime(y, m, 1, tzinfo=timezone.utc)
    while d.weekday() != 6: d += timedelta(days=1)
    return d + timedelta(days=7 * (n - 1))


def ct_offset(t):
    """seconds to ADD to UTC for US Central time (EA: DST from 2nd Sunday March 07:00 UTC to 1st Sunday Nov 06:00 UTC)."""
    off = np.full(len(t), -6 * 3600, np.int64)
    for y in range(2018, 2028):
        a = int((_nth_sun(y, 3, 2) + timedelta(hours=7)).timestamp()); b = int((_nth_sun(y, 11, 1) + timedelta(hours=6)).timestamp())
        off[(t >= a) & (t < b)] = -5 * 3600
    return off


class Data:
    def __init__(self, spread_floor=None):
        m = np.load(BARS)
        self.t = m[:, 0].astype(np.int64); self.o = m[:, 1].copy(); self.h = m[:, 2].copy(); self.l = m[:, 3].copy(); self.c = m[:, 4].copy()
        fl = SPREAD_FLOOR if spread_floor is None else spread_floor
        self.spr = np.maximum(m[:, 6] * POINT, fl)
        self.ct = self.t + ct_offset(self.t)
        self.cm = ((self.ct % 86400) // 60).astype(np.int64)
        self.cdow = ((self.ct // 86400 + 3) % 7).astype(np.int64)        # 0 = Monday
        self.cday = (self.ct // 86400).astype(np.int64)
        # sessions 17:00 CT -> 16:00 CT keyed to the CT date they end on
        sk = (self.ct + 7 * 3600) // 86400
        first = np.r_[True, sk[1:] != sk[:-1]]; self.sess_start = np.flatnonzero(first); self.sess = np.cumsum(first) - 1
        st = self.sess_start; en = np.r_[st[1:], len(sk)]
        self.S_hi = np.maximum.reduceat(self.h, st); self.S_lo = np.minimum.reduceat(self.l, st); self.S_c = self.c[en - 1]
        self.S_rng = self.S_hi - self.S_lo
        # M15 (server-aligned) ATR14 = SMA of true range, value of the last COMPLETE bar at each M15 boundary
        k15 = self.t // 900; f15 = np.r_[True, k15[1:] != k15[:-1]]; self.b15 = np.flatnonzero(f15)
        e15 = np.r_[self.b15[1:], len(k15)]
        hh = np.maximum.reduceat(self.h, self.b15); ll = np.minimum.reduceat(self.l, self.b15); cc = self.c[e15 - 1]
        pc = np.r_[cc[0], cc[:-1]]; tr = np.maximum(hh, pc) - np.minimum(ll, pc)
        a = np.convolve(tr, np.ones(14) / 14, 'full')[:len(tr)]; a[:13] = np.nan
        self.atr15_prev = np.r_[np.nan, a[:-1]]                           # at boundary j: ATR of bar j-1 (shift 1)
        h1 = self.t // 3600; self.h1 = np.cumsum(np.r_[True, h1[1:] != h1[:-1]]) - 1
        self.h1_first = np.flatnonzero(np.r_[True, h1[1:] != h1[:-1]])
        self._sess_feats()

    def _sess_feats(self):
        n = len(self.S_c); c = self.S_c; r = self.S_rng
        self.S_sma20 = np.full(n, np.nan); self.S_med100 = np.full(n, np.nan); self.S_avg50 = np.full(n, np.nan)
        cs = np.r_[0, np.cumsum(c)]; rs = np.r_[0, np.cumsum(r)]
        for s in range(n):
            if s >= 20: self.S_sma20[s] = (cs[s] - cs[s - 20]) / 20          # of sessions s-20..s-1
            if s >= 50: self.S_avg50[s] = (rs[s] - rs[s - 50]) / 50
            if s >= 100: self.S_med100[s] = np.median(r[s - 100:s])

    def sess_filter(self, s_idx, side, kind):
        """kind on the PRIOR session (s-1). Returns bool array (True = allowed)."""
        p = np.clip(s_idx - 1, 0, None)
        if kind == 'none': return np.ones(len(s_idx), bool)
        if kind == 'trend':
            up = self.S_c[p] > self.S_sma20[p]; ok = np.isfinite(self.S_sma20[p])
            return ok & (((side > 0) & up) | ((side < 0) & ~up))
        if kind in ('volhi', 'vollo'):
            hi = self.S_rng[p] > self.S_med100[p]; ok = np.isfinite(self.S_med100[p])
            return ok & (hi if kind == 'volhi' else ~hi)
        raise ValueError(kind)


# ------------------------------------------------------------------ swing candidates (numba)
@nb.njit(cache=True)
def _swing_scan(o, h, l, spr, cm, blk, b15, h1, h1_first, atr_prev, W, live_lo, live_hi, live_incl):
    n = len(o); nb15 = len(b15)
    nblk = blk[-1] + 1
    bh = np.full(nblk, -1e18); bl = np.full(nblk, 1e18); bstart = np.full(nblk, -1, np.int64)
    for i in range(n):
        b = blk[i]
        if bstart[b] < 0: bstart[b] = i
        if h[i] > bh[b]: bh[b] = h[i]
        if l[i] < bl[b]: bl[b] = l[i]
    out_i = np.empty(400000, np.int64); out_side = np.empty(400000, np.int64); out_fill = np.empty(400000); out_stop = np.empty(400000); out_atr = np.empty(400000)
    m = 0
    for j in range(nb15):
        i0 = b15[j]; i1 = b15[j + 1] if j + 1 < nb15 else n
        a15 = atr_prev[j]
        if not (a15 > 0): continue
        nbk = blk[i0]
        # window = blocks from the H1 bar 399 bars back (EA CopyRates 400 H1)
        hi0 = h1[i0] - 399
        if hi0 < 0: hi0 = 0
        ws = blk[h1_first[hi0]]
        if nbk - ws < 10: continue
        # partial current block: M1 before i0 + current bid o[i0]
        ph = o[i0]; pl = o[i0]
        k = bstart[nbk]
        while k < i0:
            if h[k] > ph: ph = h[k]
            if l[k] < pl: pl = l[k]
            k += 1
        lastHi = -1; lastLo = -1; lastHiAny = -1; lastLoAny = -1
        rmaxH = ph; rminL = pl
        i = nbk - 1
        while i > nbk - 1 - W and i >= ws:                    # blocks right of the newest possible swing feed the running max
            if bh[i] > rmaxH: rmaxH = bh[i]
            if bl[i] < rminL: rminL = bl[i]
            i -= 1
        i = nbk - 1 - W
        while i >= ws + W:
            hi = True; lo = True
            for q in range(1, W + 1):
                if not (bh[i] > bh[i - q] and bh[i] > bh[i + q]): hi = False
                if not (bl[i] < bl[i - q] and bl[i] < bl[i + q]): lo = False
            if hi and lastHiAny < 0: lastHiAny = i
            if lo and lastLoAny < 0: lastLoAny = i
            if hi and lastHi < 0 and rmaxH < bh[i]: lastHi = i
            if lo and lastLo < 0 and rminL > bl[i]: lastLo = i
            if bh[i] > rmaxH: rmaxH = bh[i]
            if bl[i] < rminL: rminL = bl[i]
            if lastHi >= 0 and lastLo >= 0 and lastHiAny >= 0 and lastLoAny >= 0: break
            i -= 1
        aL = lastHi >= 0 and lastLoAny >= 0 and bl[lastLoAny] < bh[lastHi]
        aS = lastLo >= 0 and lastHiAny >= 0 and bh[lastHiAny] > bl[lastLo]
        if not (aL or aS): continue
        lvL = bh[lastHi] if aL else 0.0; stL = bl[lastLoAny] if aL else 0.0
        lvS = bl[lastLo] if aS else 0.0; stS = bh[lastHiAny] if aS else 0.0
        for k in range(i0, i1):
            c = cm[k]
            if live_incl: live = c >= live_lo and c < live_hi
            else: live = not (c >= live_lo and c < live_hi)
            if not live: continue
            if aL and h[k] + spr[k] >= lvL:
                aL = False; f = o[k] + spr[k]
                if f < lvL: f = lvL
                if stL < f:
                    out_i[m] = k; out_side[m] = 1; out_fill[m] = f; out_stop[m] = stL; out_atr[m] = a15; m += 1
            if aS and l[k] <= lvS:
                aS = False; f = o[k]
                if f > lvS: f = lvS
                if stS > f:
                    out_i[m] = k; out_side[m] = -1; out_fill[m] = f; out_stop[m] = stS; out_atr[m] = a15; m += 1
            if not (aL or aS): break
    return out_i[:m], out_side[:m], out_fill[:m], out_stop[:m], out_atr[:m]


# ------------------------------------------------------------------ exits (numba)
@nb.njit(cache=True)
def _exits(o, h, l, c, spr, cm, ei, side, fill, stopd, tgtd, trail_d, trail_start, be, exit_min):
    """per candidate: entry bar ei, side, fill (ask for buys / bid for sells), stop distance, target distance (0 = none), trail distance (0 = none)
    active from trail_start R, breakeven at be R (0 = none), time exit window [exit_min, 1020) CT. Returns exit index, exit price (bid for longs /
    ask for shorts), reason (0 stop, 1 target, 2 time, 3 end of data)."""
    N = len(ei); n = len(o)
    xi = np.empty(N, np.int64); xp = np.empty(N); why = np.empty(N, np.int64)
    for q in range(N):
        i0 = ei[q]; s = side[q]; e = fill[q]; d = stopd[q]
        stop = e - s * d; tp = e + s * tgtd[q] if tgtd[q] > 0 else 0.0
        done = False; k = i0
        while k < n:
            if k > i0 and cm[k] >= exit_min[q] and cm[k] < 1020:
                xi[q] = k; xp[q] = o[k] if s > 0 else o[k] + spr[k]; why[q] = 2; done = True; break
            if k == i0:
                lo = c[k]; hi = c[k]; op = c[k]
            else:
                lo = l[k]; hi = h[k]; op = o[k]
            if s > 0:
                if lo <= stop:
                    xi[q] = k; xp[q] = op if (k > i0 and op < stop) else stop; why[q] = 0; done = True; break
                if tp > 0 and hi >= tp:
                    xi[q] = k; xp[q] = op if (k > i0 and op > tp) else tp; why[q] = 1; done = True; break
            else:
                a_lo = lo + spr[k]; a_hi = hi + spr[k]; a_op = op + spr[k]
                if a_hi >= stop:
                    xi[q] = k; xp[q] = a_op if (k > i0 and a_op > stop) else stop; why[q] = 0; done = True; break
                if tp > 0 and a_lo <= tp:
                    xi[q] = k; xp[q] = a_op if (k > i0 and a_op < tp) else tp; why[q] = 1; done = True; break
            # management on the bar close
            px = c[k] if s > 0 else c[k] + spr[k]
            fav = (px - e) * s
            if be[q] > 0 and fav >= be[q] * d:
                if s > 0 and stop < e: stop = e
                if s < 0 and stop > e: stop = e
            if trail_d[q] > 0 and fav >= trail_start[q] * d:
                ns = px - s * trail_d[q]
                if s > 0 and ns > stop: stop = ns
                if s < 0 and ns < stop: stop = ns
            k += 1
        if not done:
            xi[q] = n - 1; xp[q] = c[n - 1] if s > 0 else c[n - 1] + spr[n - 1]; why[q] = 3
    return xi, xp, why


@nb.njit(cache=True)
def _positions(ei, xi, setup, ok, single, daykey, daynum, mo_max):
    """time-ordered pass: returns taken mask. single: one position at a time; else one per setup. Momentum (setup 1) crosses are counted per day
    (daynum = cross number of the day, 0-based) and only crosses with daynum < mo_max may trade."""
    N = len(ei); take = np.zeros(N, np.bool_)
    busy0 = -1; busy1 = -1                    # exit index of the open swing / momentum position
    for q in range(N):
        if not ok[q]: continue
        if setup[q] == 1 and daynum[q] >= mo_max: continue
        i = ei[q]
        open0 = busy0 >= i; open1 = busy1 >= i
        if single:
            if open0 or open1: continue
        else:
            if setup[q] == 0 and open0: continue
            if setup[q] == 1 and open1: continue
        take[q] = True
        if setup[q] == 0: busy0 = xi[q]
        else: busy1 = xi[q]
    return take


class Engine:
    def __init__(self, spread_floor=None):
        self.D = Data(spread_floor); D = self.D
        self._swing_cache = {}; self._mom_cache = {}

    # ---- swing candidates
    def swing_cands(self, block, width, live):
        key = (block, width, live)
        if key not in self._swing_cache:
            D = self.D
            blk_raw = (D.ct - 17 * 3600) // (block * 3600)
            blk = np.cumsum(np.r_[True, blk_raw[1:] != blk_raw[:-1]]) - 1
            lo, hi, mode = LIVE[live]
            r = _swing_scan(D.o, D.h, D.l, D.spr, D.cm, blk.astype(np.int64), D.b15.astype(np.int64), D.h1.astype(np.int64), D.h1_first.astype(np.int64),
                            D.atr15_prev, width, lo, hi, mode == 'incl')
            self._swing_cache[key] = r
        return self._swing_cache[key]

    # ---- momentum candidates (all crosses inside the window, with the cross number of the CT day)
    def mom_cands(self, tf, th, win):
        key = (tf, th, win)
        if key not in self._mom_cache:
            D = self.D; kk = D.t // (tf * 60); f = np.r_[True, kk[1:] != kk[:-1]]; st = np.flatnonzero(f); en = np.r_[st[1:], len(kk)]
            hh = np.maximum.reduceat(D.h, st); ll = np.minimum.reduceat(D.l, st); cc = D.c[en - 1]
            pc = np.r_[cc[0], cc[:-1]]; tr = np.maximum(hh, pc) - np.minimum(ll, pc)
            atr = np.convolve(tr, np.ones(14) / 14, 'full')[:len(tr)]; atr[:13] = np.nan
            ema = _ema(cc, 2.0 / 22.0)
            raw = (cc - ema) / (3.0 * atr) * 100.0
            osc = _ema_nan(raw, 0.5)
            bar_open_ct = kk[st] * tf * 60 + (D.ct[st] - D.t[st])          # bar open in CT (offset of the first M1)
            endm = ((bar_open_ct % 86400) // 60) + tf
            dow = ((bar_open_ct // 86400 + 3) % 7); day = bar_open_ct // 86400
            up = (osc[:-1] <= th) & (osc[1:] > th); dn = (osc[:-1] >= -th) & (osc[1:] < -th)
            sig = np.flatnonzero(up | dn) + 1                              # signal bar index
            sig = sig[(endm[sig] >= win[0]) & (endm[sig] <= win[1]) & (dow[sig] <= 4) & (sig + 1 < len(st))]
            side = np.where(up[sig - 1], 1, -1)
            # next bar must belong to the same CT day and start right after (no gap of a whole day)
            ei = st[sig + 1]
            keep = D.cday[ei] == day[sig]
            sig, side, ei = sig[keep], side[keep], ei[keep]
            dk = day[sig]; num = np.zeros(len(sig), np.int64)
            for q in range(1, len(sig)):
                num[q] = num[q - 1] + 1 if dk[q] == dk[q - 1] else 0
            self._mom_cache[key] = (ei, side, atr[sig], num, dk)
        return self._mom_cache[key]

    def run(self, p, a=None, b=None):
        """p: parameter dict (RAW keys). a / b: ISO dates (entry time filter, b exclusive). Returns trade list (dicts) in time order."""
        P = dict(RAW); P.update(p); D = self.D
        parts = []
        if P['swing']:
            ei, side, fill, swst, atr = self.swing_cands(P['sw_block'], P['sw_width'], P['sw_live'])
            e = fill
            st = P['sw_stop']; v = P['sw_stop_v']
            if st == 'swing': d = np.abs(e - swst)
            elif st == 'atr': d = v * atr
            elif st == 'pct': d = v / 100 * e
            elif st == 'pts': d = np.full(len(e), v)
            ok = np.isfinite(d) & (d > 0)
            if P['sw_dir']: ok &= side == P['sw_dir']
            s_idx = D.sess[ei]
            if P['sw_range']:
                # EA: prior session range vs the mean of the 50 sessions ENDING with the prior one (needs 52 sessions of history)
                pr = D.S_rng[np.clip(s_idx - 1, 0, None)]; av = D.S_avg50[s_idx]
                ok &= ~(np.isfinite(av) & (pr > P['sw_range'] * av))
            ok &= self._filters(P['sw_filter'], s_idx, side, ei)
            tg = P['sw_target']; tv = P['sw_target_v']
            tgt = (tv * atr) if tg == 'atr' else (tv * d) if tg == 'r' else np.zeros(len(e))
            tr_d, tr_s, be = self._mgmt(P['sw_mgmt'], P['sw_mgmt_a'], P['sw_mgmt_b'], atr, len(e))
            parts.append(dict(ei=ei, side=side, fill=e, d=d, tgt=tgt, tr_d=tr_d, tr_s=tr_s, be=be, exit=np.full(len(e), P['sw_exit']), ok=ok,
                              setup=np.zeros(len(e), np.int64), num=np.zeros(len(e), np.int64)))
        if P['mom']:
            ei, side, atr, num, dk = self.mom_cands(P['mo_tf'], P['mo_th'], tuple(P['mo_win']))
            e = np.where(side > 0, D.o[ei] + D.spr[ei], D.o[ei])
            st = P['mo_stop']; v = P['mo_stop_v']; s_idx = D.sess[ei]
            if st == 'pts': d = np.full(len(e), v)
            elif st == 'pct': d = v / 100 * e
            elif st == 'atr': d = v * atr
            elif st == 'srng': d = v * D.S_rng[np.clip(s_idx - 1, 0, None)]
            ok = np.isfinite(d) & (d > 0)
            if P['mo_dir']: ok &= side == P['mo_dir']
            ok &= self._filters(P['mo_filter'], s_idx, side, ei)
            tgt = (P['mo_target_v'] * d) if P['mo_target'] == 'r' else np.zeros(len(e))
            tr_d, tr_s, be = self._mgmt(P['mo_mgmt'], P['mo_mgmt_a'], P['mo_mgmt_b'], atr, len(e))
            parts.append(dict(ei=ei, side=side, fill=e, d=d, tgt=tgt, tr_d=tr_d, tr_s=tr_s, be=be, exit=np.full(len(e), P['mo_exit']), ok=ok,
                              setup=np.ones(len(e), np.int64), num=num))
        X = {k: np.concatenate([q[k] for q in parts]) for k in parts[0]}
        o = np.lexsort((X['setup'], X['ei'])); X = {k: v[o] for k, v in X.items()}
        if a is not None:
            t0 = int(datetime.fromisoformat(a).replace(tzinfo=timezone.utc).timestamp()); t1 = int(datetime.fromisoformat(b).replace(tzinfo=timezone.utc).timestamp())
            w = (D.t[X['ei']] >= t0) & (D.t[X['ei']] < t1); X = {k: v[w] for k, v in X.items()}
        X['d'] = np.where(np.isfinite(X['d']), X['d'], 0.0); X['ok'] &= X['d'] > 0
        xi, xp, why = _exits(D.o, D.h, D.l, D.c, D.spr, D.cm, X['ei'].astype(np.int64), X['side'].astype(np.int64), X['fill'].astype(float), X['d'].astype(float),
                             np.nan_to_num(X['tgt']).astype(float), np.nan_to_num(X['tr_d']).astype(float), X['tr_s'].astype(float), X['be'].astype(float), X['exit'].astype(np.int64))
        take = _positions(X['ei'].astype(np.int64), xi, X['setup'].astype(np.int64), X['ok'], P['pos_rule'] == 'single', np.zeros(len(xi), np.int64),
                          X['num'].astype(np.int64), int(P['mo_max']))
        r = ((xp - X['fill']) * X['side'] - COMM_PTS) / np.where(X['d'] > 0, X['d'], 1)
        idx = np.flatnonzero(take)
        return dict(ei=X['ei'][idx], xi=xi[idx], t=D.t[X['ei'][idx]], xt=D.t[xi[idx]], side=X['side'][idx], setup=X['setup'][idx], r=r[idx], why=why[idx],
                    fill=X['fill'][idx], d=X['d'][idx])

    def _filters(self, kind, s_idx, side, ei):
        D = self.D
        if kind == 'none': return np.ones(len(s_idx), bool)
        if kind == 'skipmon': return D.cdow[ei] != 0
        if kind == 'skipfri': return D.cdow[ei] != 4
        return D.sess_filter(s_idx, side, kind)

    @staticmethod
    def _mgmt(kind, a, b, atr, n):
        tr_d = np.zeros(n); tr_s = np.zeros(n); be = np.zeros(n)
        if kind == 'be': be[:] = a
        elif kind == 'trail': tr_d = a * atr; tr_s[:] = b
        return tr_d, tr_s, be


@nb.njit(cache=True)
def _ema(x, k):
    out = np.empty(len(x)); e = x[0]
    for i in range(len(x)):
        e = x[i] * k + e * (1 - k) if i else x[0]; out[i] = e
    return out


@nb.njit(cache=True)
def _ema_nan(x, k):
    out = np.full(len(x), np.nan); e = np.nan
    for i in range(len(x)):
        if np.isnan(x[i]): continue
        e = x[i] if np.isnan(e) else x[i] * k + e * (1 - k); out[i] = e
    return out


def stats(res, a=None, b=None):
    """R ledger stats (1% risk compounding not applied: R units). a / b ISO dates on entry time."""
    t = res['t']; r = res['r']
    if a is not None:
        t0 = int(datetime.fromisoformat(a).replace(tzinfo=timezone.utc).timestamp()); t1 = int(datetime.fromisoformat(b).replace(tzinfo=timezone.utc).timestamp())
        w = (t >= t0) & (t < t1); r = r[w]; t = t[w]; months = (t1 - t0) / (86400 * 30.4375); days = (t1 - t0) / 86400 * 252 / 365.25
    else:
        months = days = None
    if len(r) == 0: return dict(trades=0, total_r=0.0, pf=None)
    gw = r[r > 0].sum(); gl = -r[r < 0].sum(); eq = np.cumsum(r); dd = float((np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max())
    out = dict(trades=int(len(r)), total_r=round(float(r.sum()), 2), mean_r=round(float(r.mean()), 4), pf=round(float(gw / gl), 3) if gl > 0 else None,
               win=round(float((r > 0).mean() * 100), 1), closed_dd_r=round(dd, 2), r_dd=round(float(r.sum() / dd), 2) if dd > 0 else None)
    if months: out.update(per_month=round(len(r) / months, 2), per_day=round(len(r) / days, 3))
    return out
