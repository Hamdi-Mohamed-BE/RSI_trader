"""IBS frequency engine (RULES.md). uv run --with numba python <script>"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np
import numba as nb

H = Path(__file__).resolve().parent; SPEC = json.loads((H / 'bars/specs.json').read_text())
COMM = {'USTEC': 0.625, 'US500': 0.25, 'US30': 1.30}            # per lot round trip (US500 / US30 assumed, RULES.md)
CHK = [630, 660, 690, 720, 750, 780, 810, 840, 870, 900, 955]   # NY minutes; last = 15:55 (swing check and day-trade flat)


def ep(s): return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())


def _nth_sun(y, m, n):
    d = datetime(y, m, 1, tzinfo=timezone.utc)
    while d.weekday() != 6: d += timedelta(days=1)
    return d + timedelta(days=7 * (n - 1))


def ny_offset(t):
    off = np.full(len(t), -5 * 3600, np.int64)
    for y in range(2018, 2028):
        a = int((_nth_sun(y, 3, 2) + timedelta(hours=7)).timestamp()); b = int((_nth_sun(y, 11, 1) + timedelta(hours=6)).timestamp())
        off[(t >= a) & (t < b)] = -4 * 3600
    return off


class Data:
    def __init__(self, sym):
        m = np.load(H / f'bars/{sym}_m1.npy'); sp = SPEC[sym]; self.sym = sym
        self.t = m[:, 0].astype(np.int64); self.o = m[:, 1].copy(); self.spr = m[:, 6] * sp['point']
        self.comm = COMM[sym]; self.swl = -sp['swap_long'] * sp['point']; self.sws = -sp['swap_short'] * sp['point']   # cost per unit per night (positive = paid)
        h, l = m[:, 2], m[:, 3]; loc = self.t + ny_offset(self.t); nd = loc // 86400; nm = (loc % 86400) // 60
        rth = (nm >= 570) & (nm < 960); days = np.unique(nd[rth]); days = days[((days + 3) % 7) < 5]; self.days = days
        D, K = len(days), len(CHK)
        self.idx = np.full((D, K), -1, np.int64); self.P = np.full((D, K), np.nan); self.S = np.full((D, K), np.nan); self.HI = np.full((D, K), np.nan); self.LO = np.full((D, K), np.nan)
        for i, d in enumerate(days):
            a = np.searchsorted(loc, d * 86400 + 570 * 60)
            for k, cm in enumerate(CHK):
                j = np.searchsorted(loc, d * 86400 + cm * 60)
                if j >= len(loc) or loc[j] >= d * 86400 + (cm + 5) * 60 or j <= a: continue
                p = self.o[j]; self.idx[i, k] = j; self.P[i, k] = p; self.S[i, k] = self.spr[j]
                self.HI[i, k] = max(h[a:j].max(), p); self.LO[i, k] = min(l[a:j].min(), p)


@nb.njit(cache=True)
def _close(side, ea, p, s, comm, swl, sws, days):
    if side > 0: return 100.0 * (p - ea - comm - swl * days) / ea
    return 100.0 * (ea - (p + s) - comm - sws * days) / ea


@nb.njit(cache=True)
def _swing(t, idx, P, S, HI, LO, comm, swl, sws, le, lx, allow_short, rnd_dir, rdir):
    D = idx.shape[0]; K = idx.shape[1] - 1; n = 0
    op = np.zeros(D * 2, np.int64); cl = np.zeros(D * 2, np.int64); r = np.zeros(D * 2); sd = np.zeros(D * 2, np.int64)
    side = 0; ea = 0.0
    for d in range(D):
        j = idx[d, K]
        if j < 0: continue
        p = P[d, K]; rg = HI[d, K] - LO[d, K]
        if rg <= 0: continue
        sc = (p - LO[d, K]) / rg
        if side != 0:
            ex = (side > 0 and sc >= lx) or (side < 0 and sc <= 1.0 - lx)
            if not ex: continue
            cl[n] = t[j]; r[n] = _close(side, ea, p, S[d, K], comm, swl, sws, t[j] // 86400 - op[n] // 86400); n += 1; side = 0
        nside = 0
        if sc <= le: nside = 1
        elif allow_short and sc >= 1.0 - le: nside = -1
        if nside != 0:
            if rnd_dir: nside = 1 if rdir[d] > 0.5 else -1
            side = nside; ea = p + S[d, K] if side > 0 else p; op[n] = t[j]; sd[n] = side
    return op[:n], cl[:n], r[:n], sd[:n]


@nb.njit(cache=True)
def _day(t, idx, P, S, HI, LO, comm, follow, rnd_dir, rdir):
    D = idx.shape[0]; K = idx.shape[1] - 1; n = 0; cap = D * 3
    op = np.zeros(cap, np.int64); cl = np.zeros(cap, np.int64); r = np.zeros(cap); sd = np.zeros(cap, np.int64)
    for d in range(D):
        side = 0; ea = 0.0; ent = 0
        for k in range(K):
            j = idx[d, k]
            if j < 0: continue
            p = P[d, k]; rg = HI[d, k] - LO[d, k]
            if rg <= 0: continue
            sc = (p - LO[d, k]) / rg
            if side != 0:
                if (side > 0 and sc >= 0.5) or (side < 0 and sc <= 0.5):
                    cl[n] = t[j]; r[n] = _close(side, ea, p, S[d, k], comm, 0.0, 0.0, 0); n += 1; side = 0
                continue
            if ent >= 2: continue
            nside = 0
            if sc <= 0.10: nside = -1 if follow else 1
            elif sc >= 0.90: nside = 1 if follow else -1
            if nside != 0:
                if rnd_dir: nside = 1 if rdir[d * 16 + k] > 0.5 else -1
                side = nside; ea = p + S[d, k] if side > 0 else p; op[n] = t[j]; sd[n] = side; ent += 1
        if side != 0:
            j = idx[d, K]
            if j < 0:   # no 15:55 bar (early close): last available check of the day
                for k in range(K - 1, -1, -1):
                    if idx[d, k] >= 0 and t[idx[d, k]] > op[n]: j = idx[d, k]; kk = k; break
                else: kk = -1
                if j < 0 or kk < 0: kk = K - 1
            else: kk = K
            if j < 0: j = idx[d, 0]; kk = 0
            cl[n] = t[j]; r[n] = _close(side, ea, P[d, kk], S[d, kk], comm, 0.0, 0.0, 0); n += 1
    return op[:n], cl[:n], r[:n], sd[:n]


def run(D, design, rnd=None):
    rd = rnd is not None; rr = rnd if rd else np.zeros(1)
    if design in ('S_L', 'S_LS'): o = _swing(D.t, D.idx, D.P, D.S, D.HI, D.LO, D.comm, D.swl, D.sws, 0.20, 0.80, design == 'S_LS', rd, rr)
    else: o = _day(D.t, D.idx, D.P, D.S, D.HI, D.LO, D.comm, design == 'D_FOLLOW', rd, rr)
    return dict(zip(('op', 'cl', 'r', 'side'), o))


def stats(op, R, a, b, cl=None):
    m = (op >= ep(a)) & (op < ep(b)); x = R[m]; mo = (ep(b) - ep(a)) / 86400 / 30.4375
    if len(x) == 0: return dict(trades=0, total_r=0.0, pf=None)
    gw = x[x > 0].sum(); gl = -x[x < 0].sum(); eq = np.cumsum(x); dd = float(max(0.0, np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq)))
    out = dict(trades=int(len(x)), per_month=round(len(x) / mo, 2), per_week=round(len(x) / mo * 12 / 52.18, 2), per_day=round(len(x) / mo / 21.74, 3), total_r=round(float(x.sum()), 2),
               mean_r=round(float(x.mean()), 4), pf=round(float(gw / gl), 3) if gl > 0 else None, win=round(100 * float((x > 0).mean()), 1), closed_dd_r=round(dd, 2))
    if cl is not None:
        days = {}
        for c, v in zip(cl[m], x): k = int(c) // 86400; days[k] = days.get(k, 0.0) + float(v)
        out['without_best5'] = round(float(x.sum()) - sum(sorted(days.values(), reverse=True)[:5]), 2)
    return out


def daily_atr(D):
    """D1 ATR14 per day from RTH bars (previous 14 days). Needs D.h / D.l: rebuilt from the bar file."""
    m = np.load(H / f'bars/{D.sym}_m1.npy'); h, l, c = m[:, 2], m[:, 3], m[:, 4]; loc = D.t + ny_offset(D.t)
    RH = np.full(len(D.days), np.nan); RL = RH.copy(); RC = RH.copy()
    for i, d in enumerate(D.days):
        a = np.searchsorted(loc, d * 86400 + 570 * 60); b = np.searchsorted(loc, d * 86400 + 960 * 60)
        if b > a: RH[i] = h[a:b].max(); RL[i] = l[a:b].min(); RC[i] = c[b - 1]
    pc = np.r_[np.nan, RC[:-1]]; tr = np.fmax(RH, pc) - np.fmin(RL, pc)
    D.ATR = np.r_[np.full(14, np.nan), np.convolve(np.nan_to_num(tr), np.ones(14) / 14, 'valid')[:-1]]; D.h = h; D.l = l


@nb.njit(cache=True)
def _trail(t, o, h, l, idx, P, S, HI, LO, ATR, comm, swl, k, anycheck, rnd, rp):
    D = idx.shape[0]; K = idx.shape[1]; n = 0; cap = D * 3
    op = np.zeros(cap, np.int64); cl = np.zeros(cap, np.int64); r = np.zeros(cap); why = np.zeros(cap, np.int64); ent_ = np.zeros(cap); ext = np.zeros(cap); dst = np.zeros(cap)
    inpos = False; ea = 0.0; hh = 0.0; dist = 0.0; q = 0
    for d in range(D):
        ent = 0
        for kk in range(K):
            j = idx[d, kk]
            if j < 0: continue
            if inpos:
                while q < j:
                    stp = hh - dist
                    if l[q] <= stp:
                        x = o[q] if o[q] < stp else stp
                        cl[n] = t[q]; ext[n] = x; why[n] = 2; r[n] = 100.0 * (x - ea - comm - swl * (t[q] // 86400 - op[n] // 86400)) / ea; n += 1; inpos = False; break
                    if h[q] > hh: hh = h[q]
                    q += 1
            if not anycheck and kk < K - 1: continue
            p = P[d, kk]; rg = HI[d, kk] - LO[d, kk]
            if rg <= 0: continue
            sc = (p - LO[d, kk]) / rg
            if inpos:
                if sc >= 0.80:
                    cl[n] = t[j]; ext[n] = p; why[n] = 1; r[n] = 100.0 * (p - ea - comm - swl * (t[j] // 86400 - op[n] // 86400)) / ea; n += 1; inpos = False
                continue
            if ent >= 2 or not (ATR[d] > 0): continue
            go = (rnd[d * 16 + kk] < rp) if rp > 0 else (sc <= 0.20)
            if go:
                ea = p + S[d, kk]; hh = p; dist = k * ATR[d]; op[n] = t[j]; ent_[n] = ea; dst[n] = dist; inpos = True; ent += 1; q = j
    if inpos:
        q = len(t) - 1; cl[n] = t[q]; ext[n] = o[q]; why[n] = 3; r[n] = 100.0 * (o[q] - ea - comm - swl * (t[q] // 86400 - op[n] // 86400)) / ea; n += 1
    return op[:n], cl[:n], r[:n], why[:n], ent_[:n], ext[:n], dst[:n]


def run_trail(D, k, anycheck, rnd=None, rp=0.0):
    if not hasattr(D, 'ATR'): daily_atr(D)
    o = _trail(D.t, D.o, D.h, D.l, D.idx, D.P, D.S, D.HI, D.LO, D.ATR, D.comm, D.swl, float(k), bool(anycheck), rnd if rnd is not None else np.zeros(1), rp)
    return dict(zip(('op', 'cl', 'r', 'why', 'ent', 'ext', 'dist'), o))
