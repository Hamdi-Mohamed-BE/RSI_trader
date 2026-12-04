"""IBS replay engine (PLAN.md). Exness USTEC M1 bid bars + bar spread, NY clock. Run with: uv run --with numba python <script>"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np
import numba as nb

H = Path(__file__).resolve().parent
POINT = 0.01; COMM = 0.625; SWAP = 6.204          # per lot (= per index unit, contract 1): round-trip commission, swap per calendar night
DM = [900, 930, 945, 955]                          # decision minutes NY
RAW = dict(entry=0.10, exit=0.90, dmin=955, rng='rth', xexit='none', hold=0, stop=0.0, trend='none', filt='none', wday='all')   # = raw T10
MAIN = dict(RAW, entry=0.20, exit=0.80); T30 = dict(RAW, entry=0.30, exit=0.70)
XEXIT = ['none', 'prevhigh', 'profit']; TREND = ['none', 'sma200', 'sma50', 'below200']; FILT = ['none', 'down', 'wide', 'narrow', 'two_down']; WDAY = ['all', 'nofri', 'nomon']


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
    def __init__(self):
        m = np.load(H / 'bars/USTEC_m1.npy'); self.t = m[:, 0].astype(np.int64); self.o, self.h, self.l, self.c = (m[:, i].copy() for i in (1, 2, 3, 4)); self.spr = m[:, 6] * POINT
        loc = self.t + ny_offset(self.t); nd = loc // 86400; nm = (loc % 86400) // 60
        rth = (nm >= 570) & (nm < 960); days = np.unique(nd[rth]); days = days[((days + 3) % 7) < 5]      # weekdays (epoch day 0 = Thursday)
        D = len(days); K = len(DM); self.days = days; self.wd = ((days + 3) % 7).astype(np.int64)        # 0 = Monday
        self.idx = np.full((D, K), -1, np.int64); self.P = np.full((D, K), np.nan); self.S = np.full((D, K), np.nan)
        self.HR = np.full((D, K), np.nan); self.LR = np.full((D, K), np.nan); self.HF = np.full((D, K), np.nan); self.LF = np.full((D, K), np.nan)
        self.RC = np.full(D, np.nan); self.RH = np.full(D, np.nan); self.RL = np.full(D, np.nan); self.dend = np.zeros(D, np.int64)
        for i, d in enumerate(days):
            a = np.searchsorted(loc, d * 86400 + 570 * 60); b = np.searchsorted(loc, d * 86400 + 960 * 60); f = np.searchsorted(loc, d * 86400 - 6 * 3600)
            self.dend[i] = np.searchsorted(loc, d * 86400 + 86400 - 6 * 3600)          # first bar of the next CFD day (18:00 NY)
            if b <= a: continue
            self.RC[i] = self.c[b - 1]; self.RH[i] = self.h[a:b].max(); self.RL[i] = self.l[a:b].min()
            for k, dm in enumerate(DM):
                j = np.searchsorted(loc, d * 86400 + dm * 60)
                if j >= len(loc) or loc[j] >= d * 86400 + (dm + 5) * 60 or j <= a: continue
                p = self.o[j]; self.idx[i, k] = j; self.P[i, k] = p; self.S[i, k] = self.spr[j]
                self.HR[i, k] = max(self.h[a:j].max(), p); self.LR[i, k] = min(self.l[a:j].min(), p)
                self.HF[i, k] = max(self.h[f:j].max(), p); self.LF[i, k] = min(self.l[f:j].min(), p)
        pc = np.r_[np.nan, self.RC[:-1]]; tr = np.fmax(self.RH, pc) - np.fmin(self.RL, pc)
        sma = lambda x, n: np.r_[np.full(n, np.nan), np.convolve(np.nan_to_num(x), np.ones(n) / n, 'valid')[:-1]]   # causal: days d-n..d-1  # noqa: E731
        self.ATR = sma(tr, 14); self.SMA50 = sma(self.RC, 50); self.SMA200 = sma(self.RC, 200)
        self.PC = pc; self.PPC = np.r_[np.nan, pc[:-1]]; self.PH = np.r_[np.nan, self.RH[:-1]]


@nb.njit(cache=True)
def _run(o, l, t, idx, P, S, HI, LO, ATR, S50, S200, PC, PPC, PH, wd, dend, e_th, x_th, xexit, hold, stopm, trend, filt, wday, rnd, rp):
    D = idx.shape[0]; n = 0; cap = D
    op = np.zeros(cap, np.int64); cl = np.zeros(cap, np.int64); r = np.zeros(cap); ent = np.zeros(cap); ext = np.zeros(cap); why = np.zeros(cap, np.int64); eday = np.zeros(cap, np.int64)
    inpos = False; ea = 0.0; stp = 0.0; held = 0; ptr = 0; ei = 0
    for d in range(D):
        j = idx[d]
        if inpos:
            end = j if j >= 0 else dend[d]
            if stopm > 0:
                q = ptr
                while q < end:
                    if l[q] <= stp:
                        x = o[q] if o[q] < stp else stp
                        cl[n] = t[q]; ext[n] = x; why[n] = 2; days = (t[q] // 86400) - (op[n] // 86400)
                        r[n] = 100.0 * (x - ea - COMM_ - SWAP_ * days) / ea; n += 1; inpos = False; break
                    q += 1
            ptr = end
        if j < 0: continue
        p = P[d]; rng = HI[d] - LO[d]
        if rng <= 0: continue
        s = (p - LO[d]) / rng
        if inpos:
            held += 1
            ex = s >= x_th
            if xexit == 1 and p > PH[d]: ex = True
            if xexit == 2 and p > ea: ex = True
            if hold > 0 and held >= hold: ex = True
            if ex:
                cl[n] = t[j]; ext[n] = p; why[n] = 1; days = (t[j] // 86400) - (op[n] // 86400)
                r[n] = 100.0 * (p - ea - COMM_ - SWAP_ * days) / ea; n += 1; inpos = False
            continue
        if rp > 0:
            go = rnd[d] < rp
        else:
            go = s <= e_th
            if trend == 1 and not (p > S200[d]): go = False
            if trend == 2 and not (p > S50[d]): go = False
            if trend == 3 and not (p < S200[d]): go = False
            if filt == 1 and not (p < PC[d]): go = False
            if filt == 2 and not (rng >= ATR[d]): go = False
            if filt == 3 and not (rng <= ATR[d]): go = False
            if filt == 4 and not (p < PC[d] and PC[d] < PPC[d]): go = False
            if wday == 1 and wd[d] == 4: go = False
            if wday == 2 and wd[d] == 0: go = False
        if go:
            ea = p + S[d]; op[n] = t[j]; ent[n] = ea; eday[n] = d; held = 0; ptr = j + 1; inpos = True
            stp = ea - stopm * ATR[d] if stopm > 0 else 0.0
            if stopm > 0 and not (ATR[d] > 0): inpos = False
    if inpos:
        q = len(t) - 1; cl[n] = t[q]; ext[n] = o[q]; why[n] = 3; days = (t[q] // 86400) - (op[n] // 86400); r[n] = 100.0 * (o[q] - ea - COMM_ - SWAP_ * days) / ea; n += 1
    return op[:n], cl[:n], r[:n], ent[:n], ext[:n], why[:n], eday[:n]


COMM_ = COMM; SWAP_ = SWAP


def run(D, c, rnd=None, rp=0.0):
    k = DM.index(c['dmin']); full = c['rng'] == 'full'
    HI = (D.HF if full else D.HR)[:, k]; LO = (D.LF if full else D.LR)[:, k]
    o = _run(D.o, D.l, D.t, D.idx[:, k], D.P[:, k], D.S[:, k], HI, LO, D.ATR, D.SMA50, D.SMA200, D.PC, D.PPC, D.PH, D.wd, D.dend,
             c['entry'], c['exit'], XEXIT.index(c['xexit']), int(c['hold']), float(c['stop']), TREND.index(c['trend']), FILT.index(c['filt']), WDAY.index(c['wday']),
             rnd if rnd is not None else np.zeros(len(D.days)), rp)
    return dict(zip(('op', 'cl', 'r', 'ent', 'ext', 'why', 'eday'), o))


def stats(tr, a, b):
    m = (tr['op'] >= ep(a)) & (tr['op'] < ep(b)); R = tr['r'][m]
    mo = (ep(b) - ep(a)) / 86400 / 30.4375
    if len(R) == 0: return dict(trades=0, total_r=0.0, pf=None, ret_dd=None)
    gw = R[R > 0].sum(); gl = -R[R < 0].sum(); eq = np.cumsum(R); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq)) if len(R) else 0
    dd = max(dd, 0.0); tot = float(R.sum())
    return dict(trades=int(len(R)), per_month=round(len(R) / mo, 2), per_day=round(len(R) / mo / 21.74, 3), total_r=round(tot, 2), mean_r=round(tot / len(R), 4),
                pf=round(float(gw / gl), 3) if gl > 0 else None, win=round(100 * float((R > 0).mean()), 1), closed_dd_r=round(dd, 2),
                ret_dd=round(tot / dd, 3) if dd > 0 else None, stopped=int((tr['why'][m] == 2).sum()))
