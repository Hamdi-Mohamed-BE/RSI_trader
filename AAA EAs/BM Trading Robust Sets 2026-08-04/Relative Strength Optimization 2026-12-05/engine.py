"""Relative Strength replay engine (PLAN.md). Exness M1 bid bars (USTEC traded, US500 reference) -> per-day statistics exactly as the EA
(clean RTH days, beta / residual sigma from per-day sums of matched consecutive 1m RTH log returns, avg RTH range) -> numba trade loop.
Data: ../Index IBS Frequency Raw 2026-12-03/bars/<SYM>_m1.npy (t, o, h, l, c, tick volume, spread points). Server = UTC.
Run with: uv run --with numba --with numpy python <script>"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np
import numba as nb

H = Path(__file__).resolve().parent; BARS = H.parent / 'Index IBS Frequency Raw 2026-12-03' / 'bars'
POINT = 0.01
CHECKS = (15, 30, 45, 60, 90, 120, 150)          # minutes after 09:30 at which a check can happen (re-checks use 30-min steps)
FLATS = {'12:00': 720, '14:00': 840, '15:58': 958}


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


def early_close(dt):
    if dt.month == 12 and dt.day == 24: return True
    if dt.month == 7 and dt.day == 3 and dt.weekday() <= 3: return True           # Jul 3 when Jul 4 is Tue-Fri (EA: dow 1..4 = Mon..Thu)
    if dt.month == 11 and dt.weekday() == 4:
        first = datetime(dt.year, 11, 1); first_thu = 1 + ((3 - first.weekday()) % 7)
        if dt.day == first_thu + 22: return True
    return False


def load(sym):
    m = np.load(BARS / f'{sym}_m1.npy'); t = m[:, 0].astype(np.int64); loc = t + ny_offset(t)
    return dict(t=t, o=m[:, 1].copy(), h=m[:, 2].copy(), l=m[:, 3].copy(), c=m[:, 4].copy(), spr=m[:, 6] * POINT, day=loc // 86400, mn=(loc % 86400) // 60)


class Data:
    def __init__(self, comm_price=0.0):
        A = load('USTEC'); B = load('US500'); self.A = A; self.comm = comm_price
        self.t, self.o, self.h, self.l, self.c, self.spr = A['t'], A['o'], A['h'], A['l'], A['c'], A['spr']
        days = np.unique(A['day']); D = len(days); self.days = days
        dts = [datetime(1970, 1, 1) + timedelta(days=int(d)) for d in days]; self.DATE = [x.strftime('%Y-%m-%d') for x in dts]
        self.DOW = np.array([x.weekday() for x in dts]); self.EARLY = np.array([early_close(x) for x in dts])
        starts = np.searchsorted(A['day'], days); ends = np.r_[starts[1:], len(A['day'])]
        # B lookup by epoch
        bt = B['t']; bpos = np.searchsorted(bt, A['t']); bpos_c = np.minimum(bpos, len(bt) - 1); has_b = bt[bpos_c] == A['t']
        bprev_ok = np.zeros(len(bt), bool); bprev_ok[1:] = (bt[1:] - bt[:-1]) == 60
        aprev_ok = np.zeros(len(A['t']), bool); aprev_ok[1:] = (A['t'][1:] - A['t'][:-1]) == 60
        y = np.zeros(len(A['t'])); y[1:] = np.log(A['c'][1:] / A['c'][:-1])
        xb = np.zeros(len(bt)); xb[1:] = np.log(B['c'][1:] / B['c'][:-1])
        match = has_b & aprev_ok & bprev_ok[bpos_c] & (A['mn'] > 570) & (A['mn'] < 960)
        x = np.where(match, xb[bpos_c], 0.0); y = np.where(match, y, 0.0); w = match.astype(float)
        self.CNT = np.zeros(D, np.int64); self.LASTMIN = np.zeros(D, np.int64); self.RANGE = np.full(D, np.nan)
        S = np.zeros((D, 6))          # n, sx, sy, sxx, sxy, syy of matched returns
        self.ANC = np.full(D, -1, np.int64); self.ANCB = np.full(D, -1, np.int64)
        self.CK = np.full((D, len(CHECKS)), -1, np.int64); self.CKB = np.full((D, len(CHECKS)), -1, np.int64); self.EI = np.full((D, len(CHECKS)), -1, np.int64)
        self.FL = np.full((D, 3), -1, np.int64); self.DCLOSE = np.full(D, np.nan)
        for d in range(D):
            a, b = starts[d], ends[d]; mm = A['mn'][a:b]
            rth = (mm >= 570) & (mm < 960)
            if self.DOW[d] >= 5: continue
            if rth.any():
                ia = np.flatnonzero(rth) + a; self.CNT[d] = len(ia); self.LASTMIN[d] = A['mn'][ia[-1]]
                self.RANGE[d] = A['h'][ia].max() - A['l'][ia].min(); self.DCLOSE[d] = A['c'][ia[-1]]
                sl = slice(a, b); S[d] = (w[sl].sum(), x[sl].sum(), y[sl].sum(), (x[sl] ** 2).sum(), (x[sl] * y[sl]).sum(), (y[sl] ** 2).sum())
            # anchor: last USTEC bar before 09:30 today (any earlier bar, also prior days)
            j = np.searchsorted(mm, 570)
            ianc = a + j - 1
            if ianc < 0: continue
            self.ANC[d] = ianc; jb = np.searchsorted(bt, A['t'][ianc], 'right') - 1; self.ANCB[d] = jb
            for k, K in enumerate(CHECKS):
                tmin = 570 + K - 1                                   # check bar = bar starting at 09:30 + K - 1
                e = np.searchsorted(mm, tmin)
                if e < len(mm) and mm[e] == tmin:
                    ci = a + e; self.CK[d, k] = ci
                    if has_b[ci]: self.CKB[d, k] = bpos_c[ci]
                    if ci + 1 < b and A['mn'][ci + 1] < 570 + K + 5: self.EI[d, k] = ci + 1   # EA: first tick within 5 min after the check
            for f, fm in enumerate(FLATS.values()):
                e = np.searchsorted(mm, fm)
                self.FL[d, f] = a + e if e < len(mm) else (a + len(mm) - 1)
        self.S = S; self.BC = B['c']
        self.CLEAN = (self.CNT >= 380) & (self.LASTMIN >= 950) & ~self.EARLY & (self.DOW < 5)
        self._cache = {}

    def stats(self, L):
        """per day: beta, residual sigma, own sigma, avg range from the last L clean days before the day (EA rules)."""
        if L in self._cache: return self._cache[L]
        D = len(self.days); beta = np.full(D, np.nan); sig = np.full(D, np.nan); osig = np.full(D, np.nan); rng = np.full(D, np.nan); sig1 = np.full(D, np.nan)
        clean = np.flatnonzero(self.CLEAN); cs = np.cumsum(np.vstack([np.zeros(6), self.S[clean]]), axis=0); cr = np.r_[0, np.cumsum(self.RANGE[clean])]
        for d in range(D):
            p = np.searchsorted(clean, d)                     # clean days strictly before d
            if p < L: continue
            # EA window: bars from (check - 50 calendar days); for L > 20 the EA would use a longer window (disclosed)
            n, sx, sy, sxx, sxy, syy = cs[p] - cs[p - L]
            if n < 100 * L: continue
            mx, my = sx / n, sy / n; vx = sxx / n - mx * mx; cxy = sxy / n - mx * my
            bt = cxy / vx if vx > 0 else 1.0
            for bb, arr in ((bt, sig), (1.0, sig1)):
                s1 = sy - bb * sx; s2 = syy - 2 * bb * sxy + bb * bb * sxx; arr[d] = np.sqrt(max(0.0, (s2 - s1 * s1 / n) / (n - 1)))
            osig[d] = np.sqrt(max(0.0, (syy - sy * sy / n) / (n - 1))); beta[d] = bt; rng[d] = (cr[p] - cr[p - L]) / L
        # filters known before the open: trend (yesterday's close vs SMA20 of daily closes), vol regime (avg range vs its 100-day median)
        trend = np.zeros(D, np.int64); volhi = np.zeros(D, np.int64)
        valid = np.flatnonzero(~np.isnan(self.DCLOSE))
        for i, d in enumerate(valid):
            if i >= 21:
                prev = self.DCLOSE[valid[i - 20:i]]; trend[d] = 1 if self.DCLOSE[valid[i - 1]] > prev.mean() else -1
        rv = np.flatnonzero(~np.isnan(rng))
        for i, d in enumerate(rv):
            if i >= 100: volhi[d] = 1 if rng[d] > np.median(rng[rv[i - 100:i]]) else -1
        self._cache[L] = (beta, sig, sig1, osig, rng, trend, volhi); return self._cache[L]


@nb.njit(cache=True)
def _run(o, h, l, c, spr, bc, comm, ANC, ANCB, CK, CKB, EI, FL, beta, sig, sig1, osig, rng, trend, volhi, DOW, EARLY, d0, d1,
         kfirst, klast, kstep, zth, nobeta, ownmove, stop_mult, be_trig, trail_mult, trail_start, target_r, flat_col, dir_mask,
         f_trend, f_vol, f_dow, f_agree, max_trades, rand_seed, out):
    n = 0; D = ANC.shape[0]
    if rand_seed > 0: np.random.seed(rand_seed)
    for d in range(d0, d1):
        if DOW[d] >= 5 or EARLY[d] or ANC[d] < 0 or np.isnan(rng[d]) or np.isnan(sig[d]): continue
        if f_dow == 1 and DOW[d] == 0: continue
        if f_dow == 2 and DOW[d] == 4: continue
        if f_vol != 0 and volhi[d] != f_vol: continue
        fl = FL[d, flat_col]; trades = 0; k = kfirst; last_exit = -1
        while k <= klast and trades < max_trades:
            ci = CK[d, k]; cb = CKB[d, k]; ei = EI[d, k]
            if ci < 0 or cb < 0 or ei < 0 or ei >= fl or ci <= last_exit or ANCB[d] < 0:
                k += kstep; continue
            K = 15.0 if k == 0 else (30.0 if k == 1 else (45.0 if k == 2 else (60.0 if k == 3 else (90.0 if k == 4 else (120.0 if k == 5 else 150.0)))))
            rn = np.log(c[ci] / c[ANC[d]]); re = np.log(bc[cb] / bc[ANCB[d]])
            if ownmove: z = rn / (osig[d] * np.sqrt(K))
            elif nobeta: z = (rn - re) / (sig1[d] * np.sqrt(K))
            else: z = (rn - beta[d] * re) / (sig[d] * np.sqrt(K))
            sgn = 1 if z >= zth else (-1 if z <= -zth else 0)
            if sgn == 0: k += kstep; continue
            if rand_seed > 0: sgn = 1 if np.random.random() < 0.5 else -1
            if (sgn > 0 and (dir_mask & 1) == 0) or (sgn < 0 and (dir_mask & 2) == 0): k += kstep; continue
            if f_trend != 0 and trend[d] * f_trend != sgn: k += kstep; continue
            if f_agree and rn * sgn <= 0: k += kstep; continue
            entry = o[ei] + (spr[ei] if sgn > 0 else 0.0)
            dist = stop_mult * rng[d]; stop = entry - sgn * dist; best = entry
            tgt = entry + sgn * target_r * dist if target_r > 0 else 0.0
            ex = np.nan; xi = fl
            for i in range(ei, fl):
                if sgn > 0:
                    if l[i] <= stop: ex = min(stop, o[i]) if i > ei else stop; xi = i; break
                    if target_r > 0 and h[i] >= tgt: ex = max(tgt, o[i]) if i > ei else tgt; xi = i; break
                    if h[i] > best: best = h[i]
                    prof = best - entry
                else:
                    ah = h[i] + spr[i]; al = l[i] + spr[i]; ao = o[i] + spr[i]
                    if ah >= stop: ex = max(stop, ao) if i > ei else stop; xi = i; break
                    if target_r > 0 and al <= tgt: ex = min(tgt, ao) if i > ei else tgt; xi = i; break
                    if al < best: best = al
                    prof = entry - best
                if be_trig > 0 and prof >= be_trig * dist:
                    if sgn > 0 and entry > stop: stop = entry
                    if sgn < 0 and entry < stop: stop = entry
                if trail_mult > 0 and prof >= trail_start * dist:
                    want = best - sgn * trail_mult * rng[d]
                    if sgn > 0 and want > stop: stop = want
                    if sgn < 0 and want < stop: stop = want
            if np.isnan(ex):
                ex = o[fl] + (spr[fl] if sgn < 0 else 0.0)
            r = (ex - entry) * sgn / dist - comm / dist
            out[n, 0] = d; out[n, 1] = k; out[n, 2] = sgn; out[n, 3] = r; out[n, 4] = ei; out[n, 5] = xi; out[n, 6] = dist; out[n, 7] = z
            n += 1; trades += 1; last_exit = xi; k += kstep
    return n


DEFAULT = dict(check=30, recheck='none', z=1.25, beta='ols', lookback=20, stop=0.6, be=0.0, trail=0.0, trail_start=1.0, target=1.0 / 0.6, flat='15:58',
               direction='both', trend=0, vol=0, dow='none', agree=False, max_trades=1, ownmove=False, rand_seed=0)


def run(D, cfg, d0=0, d1=None):
    p = dict(DEFAULT, **cfg); beta, sig, sig1, osig, rng, trend, volhi = D.stats(int(p['lookback']))
    kfirst = CHECKS.index(int(p['check']))
    if p['recheck'] == 'none': klast, kstep = kfirst, 1
    else:
        last = {'11:00': 90, '12:00': 150}[p['recheck']]; kstep = 1 if int(p['check']) % 30 else 1
        klast = CHECKS.index(last)
    if p['recheck'] != 'none':      # 30-min steps: from the first check, the checks at +30, +60 ... (CHECKS lists 15, 30, 45, 60, 90, 120, 150)
        seq = [K for K in CHECKS if K >= int(p['check']) and (K - int(p['check'])) % 30 == 0 and K <= {'11:00': 90, '12:00': 150}[p['recheck']]]
    else: seq = [int(p['check'])]
    dm = {'both': 3, 'long': 1, 'short': 2}[p['direction']]
    out = np.zeros((len(D.days) * 2 + 10, 8)); n_all = []
    # run per check sequence by passing a mask of allowed checks: emulate with consecutive k and a CK copy that blanks disallowed checks
    CK = D.CK.copy(); allow = np.array([K in seq for K in CHECKS]); CK[:, ~allow] = -1
    klast = max(CHECKS.index(K) for K in seq)
    n = _run(D.o, D.h, D.l, D.c, D.spr, D.BC, D.comm, D.ANC, D.ANCB, CK, D.CKB, D.EI, D.FL, beta, sig, sig1, osig, rng, trend, volhi, D.DOW, D.EARLY,
             int(d0), int(d1 if d1 is not None else len(D.days)), kfirst, klast, 1, float(p['z']), p['beta'] == 'one', bool(p['ownmove']),
             float(p['stop']), float(p['be']), float(p['trail']), float(p['trail_start']), float(p['target']), list(FLATS).index(p['flat']), dm,
             int(p['trend']), int(p['vol']), {'none': 0, 'mon': 1, 'fri': 2}[p['dow']], bool(p['agree']), int(p['max_trades']), int(p['rand_seed']), out)
    return out[:n]
