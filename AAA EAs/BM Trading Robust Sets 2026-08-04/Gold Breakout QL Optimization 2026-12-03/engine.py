"""Gold Breakout replay engine (PLAN.md). Exness XAUUSD M1 bid bars + bar spread -> signal bars -> numba trade loop. Server clock = UTC.
Run with: uv run --with numba --with pandas python <script>"""
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import numba as nb
import pandas as pd

H = Path(__file__).resolve().parent
POINT = 0.001; COMM_OZ = 5.50 / 100.0; SWAP_LONG_OZ = -0.53; SWAP_SHORT_OZ = 0.0   # $ per oz: commission round trip, swap per night
FLAT_MIN = 20 * 60 + 45
TF_MIN = {'M5': 5, 'M15': 15, 'M30': 30, 'H1': 60}
FILTERS = ['none', 'adx20', 'adx25', 'atr_hi', 'atr_lo', 'd1trend', 'skip_mon', 'skip_fri']
MGMT = ['none', 'be0.5', 'be1', 'tr1', 'tr1.5', 'tr2', 'tr2.5', 'tr3', 'tr1.5@1R', 'tr2.5@1R']
SESS = {'01-20': (60, 1200), 'asia': (60, 420), 'london': (420, 720), 'ny': (720, 1020), 'ldn_ny': (420, 1020), '07-20': (420, 1200)}
RAW = dict(tf='M30', entry='stop', chan_h=105, dir_h=36, stop=3.9, mgmt='tr2.5', target=4.2 / 3.9, sess='01-20', flat=True, side='both', filt='none', maxday=0)


def ep(s): return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())


class Data:
    def __init__(self, path=H / 'bars/XAUUSD_m1.npy'):
        m = np.load(path)
        self.t = m[:, 0].astype(np.int64); self.o = m[:, 1].copy(); self.h = m[:, 2].copy(); self.l = m[:, 3].copy(); self.c = m[:, 4].copy(); self.sp = m[:, 6] * POINT
        # D1 trend per UTC day: sign(close[d] - SMA20 of closes up to d) known at the end of day d
        day = self.t // 86400; ud, first = np.unique(day, return_index=True); last = np.r_[first[1:], len(day)] - 1
        dc = self.c[last]; sma = pd.Series(dc).rolling(20).mean().to_numpy()
        self.d1_day = ud; self.d1_sign = np.where(np.isnan(sma), 0, np.sign(dc - sma)).astype(np.int64)
        self.tf = {}

    def bars(self, tf):
        if tf in self.tf: return self.tf[tf]
        sec = TF_MIN[tf] * 60; key = self.t // sec
        s = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); e = np.r_[s[1:], len(key)]
        O = self.o[s]; Hh = np.maximum.reduceat(self.h, s); Ll = np.minimum.reduceat(self.l, s); C = self.c[e - 1]
        pc = np.r_[C[0], C[:-1]]; tr = np.maximum(Hh, pc) - np.minimum(Ll, pc); tr[0] = Hh[0] - Ll[0]
        atr = pd.Series(tr).rolling(14).mean().to_numpy()
        # Wilder ADX(14)
        up = np.r_[0, np.diff(Hh)]; dn = np.r_[0, -np.diff(Ll)]
        pdm = np.where((up > dn) & (up > 0), up, 0.0); ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
        w = lambda x: pd.Series(x).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
        a = w(tr); pdi = 100 * w(pdm) / a; ndi = 100 * w(ndm) / a; dx = 100 * np.abs(pdi - ndi) / np.maximum(pdi + ndi, 1e-12); adx = w(dx)
        med = pd.Series(atr).rolling(100).median().to_numpy()
        bt = key[s] * sec; bday = bt // 86400
        # D1 trend known at this bar = previous completed UTC day's sign
        k = np.searchsorted(self.d1_day, bday, 'left') - 1; d1 = np.where(k >= 0, self.d1_sign[np.maximum(k, 0)], 0)
        wd = ((bday + 3) % 7).astype(np.int64)   # Monday = 0
        mins = ((bt % 86400) // 60).astype(np.int64)
        out = dict(s=s.astype(np.int64), e=e.astype(np.int64), bt=bt, O=O, H=Hh, L=Ll, C=C, atr=np.nan_to_num(atr, nan=0.0), adx=np.nan_to_num(adx), med=np.nan_to_num(med),
                   d1=d1.astype(np.int64), wd=wd, mins=mins, cache={})
        self.tf[tf] = out; return out

    def channel(self, tf, L):
        b = self.bars(tf)
        if L not in b['cache']:
            hh = pd.Series(b['H']).rolling(L).max().shift(1).to_numpy(); ll = pd.Series(b['L']).rolling(L).min().shift(1).to_numpy()
            b['cache'][L] = (np.nan_to_num(hh, nan=0.0), np.nan_to_num(ll, nan=0.0))
        return b['cache'][L]


@nb.njit(cache=True)
def _run(t, o, h, l, c, sp, s, e, bt, C, atr, adx, med, d1, wd, mins, HH, LL, j0, j1,
         entry_mode, N, stop_atr, mg, be_r, tr_atr, tr_start_r, target_r, h0, h1, flat, side_mode, filt, maxday, comm, swl, sws, flat_min):
    nmax = (j1 - j0) * 2 + 10
    T_op = np.zeros(nmax, np.int64); T_cl = np.zeros(nmax, np.int64); T_side = np.zeros(nmax, np.int64); T_r = np.zeros(nmax); T_dist = np.zeros(nmax)
    T_entry = np.zeros(nmax); T_exit = np.zeros(nmax); T_why = np.zeros(nmax, np.int64); T_tp = np.zeros(nmax); T_level = np.zeros(nmax)
    n = 0; pos = 0; entry = 0.0; level = 0.0; sl = 0.0; tp = 0.0; dist = 0.0; nights = 0; op_t = 0
    pb = False; pbl = 0.0; pbsl = 0.0; pbtp = 0.0; ps = False; psl_ = 0.0; pssl = 0.0; pstp = 0.0
    cur_day = -1; day_cnt = 0
    for j in range(j0, j1):
        a = atr[j - 1]
        # ---- bar open decisions
        if pos != 0:
            pb = False; ps = False
        else:
            ok = mins[j] >= h0 and mins[j] < h1 and a > 0
            bday = bt[j] // 86400
            if bday != cur_day: cur_day = bday; day_cnt = 0
            if maxday > 0 and day_cnt >= maxday: ok = False
            if filt == 1 and adx[j - 1] < 20: ok = False
            if filt == 2 and adx[j - 1] < 25: ok = False
            if filt == 3 and not (atr[j - 1] > med[j - 1] and med[j - 1] > 0): ok = False
            if filt == 4 and not (atr[j - 1] < med[j - 1] and med[j - 1] > 0): ok = False
            if filt == 6 and wd[j] == 0: ok = False
            if filt == 7 and wd[j] == 4: ok = False
            allow_l = True; allow_s = True
            if N > 0:
                if C[j - 1] > C[j - 1 - N]: allow_s = False
                elif C[j - 1] < C[j - 1 - N]: allow_l = False
                else: allow_l = False; allow_s = False
            if side_mode == 1: allow_s = False
            if side_mode == 2: allow_l = False
            if filt == 5:
                if d1[j] > 0: allow_s = False
                elif d1[j] < 0: allow_l = False
                else: allow_l = False; allow_s = False
            pb = False; ps = False
            k0 = s[j]; ask0 = o[k0] + sp[k0]; bid0 = o[k0]
            if ok and entry_mode == 0:
                if allow_l and HH[j] > ask0:
                    pb = True; pbl = HH[j]; pbsl = pbl - stop_atr * a; pbtp = pbl + target_r * stop_atr * a if target_r > 0 else 0.0
                if allow_s and LL[j] > 0 and LL[j] < bid0:
                    ps = True; psl_ = LL[j]; pssl = psl_ + stop_atr * a; pstp = psl_ - target_r * stop_atr * a if target_r > 0 else 0.0
            elif ok and entry_mode == 1 and j >= 2:
                if allow_l and C[j - 1] > HH[j - 1] and C[j - 2] <= HH[j - 2] and HH[j - 1] > 0:
                    pos = 1; entry = ask0; level = entry; dist = stop_atr * a; sl = entry - dist; tp = entry + target_r * dist if target_r > 0 else 0.0
                elif allow_s and C[j - 1] < LL[j - 1] and C[j - 2] >= LL[j - 2] and LL[j - 1] > 0:
                    pos = -1; entry = bid0; level = entry; dist = stop_atr * a; sl = entry + dist; tp = entry - target_r * dist if target_r > 0 else 0.0
                if pos != 0:
                    op_t = t[k0]; nights = 0; day_cnt += 1
        # ---- M1 path
        for k in range(s[j], e[j]):
            mn = (t[k] % 86400) // 60
            if flat and mn >= flat_min:
                pb = False; ps = False
                if pos != 0:
                    ex = o[k] if pos > 0 else o[k] + sp[k]
                    T_op[n] = op_t; T_cl[n] = t[k]; T_side[n] = pos; T_entry[n] = entry; T_exit[n] = ex; T_dist[n] = dist; T_why[n] = 2; T_tp[n] = tp; T_level[n] = level
                    T_r[n] = ((ex - entry) * pos - comm) / dist + nights * (swl if pos > 0 else sws) / dist; n += 1; pos = 0
                continue
            if pos != 0 and k > s[0]:
                roll = (t[k] // 86400) * 86400 + 75600
                if t[k - 1] < roll and t[k] >= roll:
                    wdr = ((t[k] // 86400) + 3) % 7
                    if wdr < 5: nights += 3 if wdr == 2 else 1
            filled = False
            if pos == 0 and (pb or ps):
                bh = h[k] + sp[k]; bo = o[k] + sp[k]
                if pb and bh >= pbl:
                    pos = 1; entry = bo if bo >= pbl else pbl; level = pbl; sl = pbsl; tp = pbtp; dist = pbl - pbsl
                elif ps and l[k] <= psl_:
                    pos = -1; entry = o[k] if o[k] <= psl_ else psl_; level = psl_; sl = pssl; tp = pstp; dist = pssl - psl_
                if pos != 0:
                    pb = False; ps = False; filled = True; op_t = t[k]; nights = 0
                    bday2 = t[k] // 86400
                    if bday2 != cur_day: cur_day = bday2; day_cnt = 0
                    day_cnt += 1
            if pos == 0: continue
            ex = 0.0; why = -1
            if filled:   # fill bar: MT5 OHLC path (bull O-L-H-C, bear O-H-L-C); Addendum 1
                bull = c[k] >= o[k]
                if pos > 0:
                    if tp > 0 and h[k] >= tp: ex = tp; why = 1
                    elif (not bull) and l[k] <= sl: ex = sl; why = 0
                else:
                    if tp > 0 and l[k] + sp[k] <= tp: ex = tp; why = 1
                    elif bull and h[k] + sp[k] >= sl: ex = sl; why = 0
            elif pos > 0:
                if l[k] <= sl: ex = o[k] if o[k] < sl else sl; why = 0
                elif tp > 0 and h[k] >= tp: ex = o[k] if o[k] > tp else tp; why = 1
            else:
                ah = h[k] + sp[k]; al = l[k] + sp[k]; ao = o[k] + sp[k]
                if ah >= sl: ex = ao if ao > sl else sl; why = 0
                elif tp > 0 and al <= tp: ex = ao if ao < tp else tp; why = 1
            if why >= 0:
                T_op[n] = op_t; T_cl[n] = t[k]; T_side[n] = pos; T_entry[n] = entry; T_exit[n] = ex; T_dist[n] = dist; T_why[n] = why; T_tp[n] = tp; T_level[n] = level
                T_r[n] = ((ex - entry) * pos - comm) / dist + nights * (swl if pos > 0 else sws) / dist; n += 1; pos = 0
                continue
            # stop management after the exit checks
            if mg == 1:
                if pos > 0 and h[k] - entry >= be_r * dist and sl < entry: sl = entry
                if pos < 0 and entry - (l[k] + sp[k]) >= be_r * dist and sl > entry: sl = entry
            elif mg == 2 and a > 0:
                if pos > 0:
                    if h[k] - entry >= tr_start_r * dist:
                        cand = h[k] - tr_atr * a
                        if cand - sl >= 0.05 * a: sl = cand
                else:
                    if entry - (l[k] + sp[k]) >= tr_start_r * dist:
                        cand = l[k] + sp[k] + tr_atr * a
                        if sl - cand >= 0.05 * a: sl = cand
    if pos != 0:
        k = e[j1 - 1] - 1; ex = c[k] if pos > 0 else c[k] + sp[k]
        T_op[n] = op_t; T_cl[n] = t[k]; T_side[n] = pos; T_entry[n] = entry; T_exit[n] = ex; T_dist[n] = dist; T_why[n] = 3; T_tp[n] = tp; T_level[n] = level
        T_r[n] = ((ex - entry) * pos - comm) / dist + nights * (swl if pos > 0 else sws) / dist; n += 1
    return T_op[:n], T_cl[:n], T_side[:n], T_r[:n], T_dist[:n], T_entry[:n], T_exit[:n], T_why[:n], T_tp[:n], T_level[:n]


def run(D, cfg, start='2019-01-01', end='2026-11-28'):
    """cfg keys as RAW. Returns dict of numpy arrays (one row per trade)."""
    b = D.bars(cfg['tf']); per_h = 60 // TF_MIN[cfg['tf']]
    L = max(2, int(round(cfg['chan_h'] * per_h))); N = int(round(cfg['dir_h'] * per_h)) if cfg['dir_h'] else 0
    HH, LL = D.channel(cfg['tf'], L)
    j0 = int(np.searchsorted(b['bt'], ep(start))); j1 = int(np.searchsorted(b['bt'], ep(end)))
    j0 = max(j0, L + N + 120)
    m = cfg['mgmt']; mg, be_r, tr_atr, tr_start = 0, 0.0, 0.0, 0.0
    if m.startswith('be'): mg, be_r = 1, float(m[2:])
    elif m.startswith('tr'):
        mg = 2; p = m[2:].split('@'); tr_atr = float(p[0]); tr_start = float(p[1][:-1]) if len(p) > 1 else -1e9
    h0, h1 = SESS[cfg['sess']]
    out = _run(D.t, D.o, D.h, D.l, D.c, D.sp, b['s'], b['e'], b['bt'], b['C'], b['atr'], b['adx'], b['med'], b['d1'], b['wd'], b['mins'], HH, LL, j0, j1,
               0 if cfg['entry'] == 'stop' else 1, N, float(cfg['stop']), mg, be_r, tr_atr, tr_start, float(cfg['target'] or 0.0), h0, h1, bool(cfg['flat']),
               {'both': 0, 'long': 1, 'short': 2}[cfg['side']], FILTERS.index(cfg['filt']), int(cfg['maxday']), COMM_OZ, SWAP_LONG_OZ, SWAP_SHORT_OZ, FLAT_MIN)
    return dict(zip(('op', 'cl', 'side', 'r', 'dist', 'entry', 'exit', 'why', 'tp', 'level'), out))


def stats(tr, a, b_):
    """Stats for trades OPENED in [a, b_)."""
    k = (tr['op'] >= ep(a)) & (tr['op'] < ep(b_)); r = tr['r'][k]; cl = tr['cl'][k]
    mo = (ep(b_) - ep(a)) / 86400 / 30.4375
    if len(r) == 0: return dict(trades=0, per_month=0.0, per_day=0.0, total_r=0.0, pf=None, win=None, closed_dd_r=0.0, ret_dd=None, mean_r=None)
    o = np.argsort(cl, kind='stable'); rr = r[o]; eq = np.cumsum(rr); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq)) if len(eq) else 0.0
    gw = rr[rr > 0].sum(); gl = -rr[rr < 0].sum(); tot = float(rr.sum())
    return dict(trades=int(len(r)), per_month=round(len(r) / mo, 2), per_day=round(len(r) / mo / 21.74, 3), total_r=round(tot, 2), mean_r=round(tot / len(r), 4),
                pf=round(float(gw / gl), 3) if gl > 0 else None, win=round(float((rr > 0).mean() * 100), 1), closed_dd_r=round(dd, 2), ret_dd=round(tot / dd, 2) if dd > 0 else None)
