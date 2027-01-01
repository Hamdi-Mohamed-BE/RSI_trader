"""Numba engine for the BTC prior-day breakout family (PLAN.md). Same fills / costs as ideas.py. A config row (float64):
 0 anchor_h 1 range_h 2 live_h 3 exit_h 4 side(0 both,1 long,-1 short) 5 days(0 all,1 no Mon,2 no Fri) 6 filt(0 none,1 trend,2 narrow,3 wide)
 7 slmode(0 mid,1 opposite,2 pct,3 datr) 8 slval 9 tp_R 10 be_R 11 trtype(0 none,1 R,2 datr,3 chand M15ATR,4 EMA) 12 trval (EMA: index 0..6) 13 trstart_R"""
import os
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from numba import njit, prange
UTC = timezone.utc; COM = 0.00032
F = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2/BTCUSD_m1.bin'
r = np.fromfile(F, dtype=[('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')])
r = r[r['t'] >= int(datetime(2019, 10, 1, tzinfo=UTC).timestamp())]
if os.environ.get('BTC_STITCH') == '1':   # 2026-12-31 owner "check this EA on 2017-2020 data too": FTMO BTC M1 2017-01-16 -> (CalyxOOS export, same bars as CalyxFTMO2 where they overlap)
    o = np.fromfile(F.parent.parent / 'CalyxOOS/BTCUSD_ftmo1720_m1.bin', dtype=r.dtype); o = o[o['t'] < r['t'][0]].copy()
    yr = (o['t'] // 86400 * 86400).astype('datetime64[s]').astype('datetime64[Y]').astype(int) + 1970
    for y in np.unique(yr):   # 2017: 12.9% of bars have spread 0 -> that year's median non-zero spread (no free fills)
        m = yr == y; nz = o['s'][m & (o['s'] > 0)]; o['s'][m & (o['s'] == 0)] = int(np.median(nz))
    r = np.concatenate([o, r])
T = r['t'].astype(np.int64); O = r['o'].copy(); Hh = r['h'].copy(); L = r['l'].copy(); C = r['c'].copy(); S = r['s'] * 0.01
D0 = int(datetime(2017, 1, 18, tzinfo=UTC).timestamp()) if os.environ.get('BTC_STITCH') == '1' else int(datetime(2020, 1, 1, tzinfo=UTC).timestamp())
ep = lambda d: int(datetime.fromisoformat(d).replace(tzinfo=UTC).timestamp())  # noqa: E731
END = '2026-12-27'
WIN = np.array([[ep('2020-01-01'), ep('2023-12-27')], [ep('2023-12-27'), ep('2024-12-27')], [ep('2024-12-27'), ep(END)], [ep('2020-01-01'), ep(END)]], dtype=np.int64)

# hourly max / min (dense)
H0 = int(T[0] // 3600); NH = int(T[-1] // 3600) - H0 + 1
hh = np.full(NH, -np.inf); hl = np.full(NH, np.inf)
np.maximum.at(hh, T // 3600 - H0, Hh); np.minimum.at(hl, T // 3600 - H0, L)
# daily (UTC calendar day) ranges / closes -> ATR14 of previous 14 days, SMA20 of previous closes
DD0 = int(T[0] // 86400); ND = int(T[-1] // 86400) - DD0 + 1
dh = np.full(ND, -np.inf); dl = np.full(ND, np.inf); dc = np.full(ND, np.nan)
np.maximum.at(dh, T // 86400 - DD0, Hh); np.minimum.at(dl, T // 86400 - DD0, L)
last = np.r_[(T[1:] // 86400) != (T[:-1] // 86400), True]; dc[T[last] // 86400 - DD0] = C[last]
rngd = np.where(np.isfinite(dh), dh - dl, np.nan)
ATRD = np.full(ND, np.nan); SMA20 = np.full(ND, np.nan); PREVC = np.full(ND, np.nan)
for d in range(ND):
    w = rngd[max(0, d - 14):d]; w = w[~np.isnan(w)]
    if len(w) == 14: ATRD[d] = w.mean()
    c = dc[:d]; c = c[~np.isnan(c)]
    if len(c) >= 20: SMA20[d] = c[-20:].mean(); PREVC[d] = c[-1]


def tf_last_closed(vals_fn, tf):
    """per M1 bar: value of the last CLOSED tf-second bar (computed on tf closes)."""
    b = T // tf; f = np.r_[True, b[1:] != b[:-1]]; idx = np.flatnonzero(f); e = np.r_[idx[1:], len(T)]
    closes = C[e - 1]; hi = np.maximum.reduceat(Hh, idx); lo = np.minimum.reduceat(L, idx); v = vals_fn(closes, hi, lo)
    pos = np.searchsorted(b[f], b - 1, side='right') - 1          # last bucket strictly before the current one
    out = np.where(pos >= 0, v[np.clip(pos, 0, None)], np.nan); return out


def ema(n):
    def f(c, h, l):
        a = 2 / (n + 1); e = np.empty(len(c)); e[0] = c[0]
        for i in range(1, len(c)): e[i] = a * c[i] + (1 - a) * e[i - 1]
        return e
    return f


def atr14(c, h, l):
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); cs = np.cumsum(np.r_[0, tr]); out = np.full(len(c), np.nan)
    out[13:] = (cs[14:] - cs[:-14]) / 14; return out


EMAS = np.vstack([tf_last_closed(ema(20), 300), tf_last_closed(ema(50), 300), tf_last_closed(ema(120), 300), tf_last_closed(ema(20), 900), tf_last_closed(ema(50), 900),
                  tf_last_closed(ema(20), 3600), tf_last_closed(ema(50), 3600)])
ATR15 = tf_last_closed(atr14, 900)
DAYS = np.array([d for d in range(D0 // 86400, int(T[-1]) // 86400 + 1) if datetime.fromtimestamp(d * 86400, UTC).weekday() < 5], dtype=np.int64) * 86400


@njit(cache=True)
def trade(cfg, d, T, O, Hh, L, C, S, hh, hl, H0, ATRD, SMA20, PREVC, DD0, EMAS, ATR15):
    """one anchor day -> (ok, entry_t, R_net, com_R, side, R_dist, exit_t)"""
    a = d + int(cfg[0]) * 3600; wd = ((d // 86400) + 3) % 7           # 0 = Monday
    if cfg[5] == 1 and wd == 0: return (False, 0, 0.0, 0.0, 0, 0.0, 0, 0.0, 0.0)
    if cfg[5] == 2 and wd == 4: return (False, 0, 0.0, 0.0, 0, 0.0, 0, 0.0, 0.0)
    h1 = a // 3600 - H0; h0 = h1 - int(cfg[1])
    if h0 < 0: return (False, 0, 0.0, 0.0, 0, 0.0, 0, 0.0, 0.0)
    hi = -np.inf; lo = np.inf
    for k in range(h0, h1):
        if hh[k] > hi: hi = hh[k]
        if hl[k] < lo: lo = hl[k]
    if not (np.isfinite(hi) and np.isfinite(lo)) or hi <= lo: return (False, 0, 0.0, 0.0, 0, 0.0, 0, 0.0, 0.0)
    di = a // 86400 - DD0; atr = ATRD[di]
    allow_l = cfg[4] >= 0; allow_s = cfg[4] <= 0
    if cfg[6] == 1:
        if np.isnan(SMA20[di]): return (False, 0, 0.0, 0.0, 0, 0.0, 0, 0.0, 0.0)
        if PREVC[di] > SMA20[di]: allow_s = False
        else: allow_l = False
    elif cfg[6] == 2 or cfg[6] == 3:
        if np.isnan(atr): return (False, 0, 0.0, 0.0, 0, 0.0, 0, 0.0, 0.0)
        if (cfg[6] == 2) != (hi - lo < atr): return (False, 0, 0.0, 0.0, 0, 0.0, 0, 0.0, 0.0)
    if (cfg[7] == 3 or cfg[11] == 2) and np.isnan(atr): return (False, 0, 0.0, 0.0, 0, 0.0, 0, 0.0, 0.0)
    t_live = a + int(cfg[2]) * 3600; t_exit = a + int(cfg[3]) * 3600
    if wd == 4:
        cap = d + 23 * 3600
        if t_exit > cap: t_exit = cap
        if t_live > cap: t_live = cap
    i = np.searchsorted(T, a); j_end = np.searchsorted(T, t_exit)
    side = 0; fill = 0.0; k = i
    while k < len(T) and T[k] < t_live:
        if allow_l and Hh[k] + S[k] >= hi:
            side = 1; fill = max(hi, O[k] + S[k]); break
        if allow_s and L[k] <= lo:
            side = -1; fill = min(lo, O[k]); break
        k += 1
    if side == 0: return (False, 0, 0.0, 0.0, 0, 0.0, 0, 0.0, 0.0)
    i = k
    m = cfg[7]
    if m == 0: sl = (hi + lo) / 2
    elif m == 1: sl = lo if side > 0 else hi
    elif m == 2: sl = fill - side * fill * cfg[8] / 100
    else: sl = fill - side * cfg[8] * atr
    R = (fill - sl) * side
    if R <= 0: return (False, 0, 0.0, 0.0, 0, 0.0, 0, 0.0, 0.0)
    tp = fill + side * cfg[9] * R if cfg[9] > 0 else 0.0
    best = fill; ex = 0.0; k = i; hit = False
    while k < j_end and k < len(T):
        if side > 0: bh = Hh[k]; bl = L[k]
        else: bh = Hh[k] + S[k]; bl = L[k] + S[k]
        if (side > 0 and bl <= sl) or (side < 0 and bh >= sl):
            ex = sl; hit = True; break                                       # stop filled at the level (as ideas.py; native parity within 0.5%)
        if tp != 0.0 and k > i and ((side > 0 and bh >= tp) or (side < 0 and bl <= tp)):
            ex = tp; hit = True; break
        # update best / management for the next bar
        if side > 0:
            if Hh[k] > best: best = Hh[k]
        else:
            if L[k] < best: best = L[k]
        exc = (best - fill) * side / R
        if cfg[10] > 0 and exc >= cfg[10]:
            if side > 0 and fill > sl: sl = fill
            if side < 0 and fill < sl: sl = fill
        tt = cfg[11]
        if tt > 0 and exc >= cfg[13]:
            if tt == 1: c_ = best - side * cfg[12] * R
            elif tt == 2: c_ = best - side * cfg[12] * atr
            elif tt == 3:
                a15 = ATR15[k]
                c_ = best - side * cfg[12] * a15 if not np.isnan(a15) else sl
            else:
                e_ = EMAS[int(cfg[12]), k]
                c_ = sl
                if not np.isnan(e_) and k + 1 < len(T):
                    if (side > 0 and e_ < O[k + 1]) or (side < 0 and e_ > O[k + 1] + S[k + 1]): c_ = e_
            if side > 0 and c_ > sl: sl = c_
            if side < 0 and c_ < sl: sl = c_
        k += 1
    if not hit:
        k = min(j_end, len(T) - 1); ex = O[k] + (S[k] if side < 0 else 0.0)
    com = COM * (fill + ex)
    return (True, T[i], ((ex - fill) * side - com) / R, com / R, side, R, T[k], fill, ex)


@njit(cache=True)
def ledger(cfg, days, T, O, Hh, L, C, S, hh, hl, H0, ATRD, SMA20, PREVC, DD0, EMAS, ATR15):
    n = len(days); et = np.zeros(n, np.int64); rv = np.zeros(n); cv = np.zeros(n); sv = np.zeros(n, np.int64); xt = np.zeros(n, np.int64); dist = np.zeros(n); c = 0
    fv = np.zeros(n); xv = np.zeros(n)
    last_exit = 0
    for q in range(n):
        if days[q] + int(cfg[0]) * 3600 < last_exit: continue             # one position at a time (anchors 08 / 13 with long exits)
        ok, t0, rr, cc, sd, dd_, t1, f_, x_ = trade(cfg, days[q], T, O, Hh, L, C, S, hh, hl, H0, ATRD, SMA20, PREVC, DD0, EMAS, ATR15)
        if ok:
            et[c] = t0; rv[c] = rr; cv[c] = cc; sv[c] = sd; xt[c] = t1; dist[c] = dd_; fv[c] = f_; xv[c] = x_; c += 1; last_exit = t1
    return et[:c], rv[:c], cv[:c], sv[:c], xt[:c], dist[:c], fv[:c], xv[:c]


@njit(parallel=True, cache=True)
def grid(cfgs, days, WIN, T, O, Hh, L, C, S, hh, hl, H0, ATRD, SMA20, PREVC, DD0, EMAS, ATR15):
    """per config and window (dev, val, oos, all): trades, R, gross win, gross loss, max DD"""
    out = np.zeros((len(cfgs), 4, 5))
    for c in prange(len(cfgs)):
        et, rv, cv, sv, xt, dist, fv, xv = ledger(cfgs[c], days, T, O, Hh, L, C, S, hh, hl, H0, ATRD, SMA20, PREVC, DD0, EMAS, ATR15)
        for w in range(4):
            eq = 0.0; pk = 0.0; mdd = 0.0
            for q in range(len(et)):
                if et[q] < WIN[w, 0] or et[q] >= WIN[w, 1]: continue
                v = rv[q]; out[c, w, 0] += 1; out[c, w, 1] += v
                if v > 0: out[c, w, 2] += v
                else: out[c, w, 3] -= v
                eq += v
                if eq > pk: pk = eq
                if pk - eq > mdd: mdd = pk - eq
            out[c, w, 4] = mdd
    return out


ARGS = (T, O, Hh, L, C, S, hh, hl, H0, ATRD, SMA20, PREVC, DD0, EMAS, ATR15)
RAW = np.array([0, 24, 20, 23, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], dtype=np.float64)
def run_ledger(cfg): return ledger(np.asarray(cfg, dtype=np.float64), DAYS, *ARGS)
def run_grid(cfgs): return grid(np.asarray(cfgs, dtype=np.float64), DAYS, WIN, *ARGS)


@njit(parallel=True, cache=True)
def wstats(cfgs, days, WINS, T, O, Hh, L, C, S, hh, hl, H0, ATRD, SMA20, PREVC, DD0, EMAS, ATR15):
    """per config and window: n, sum, sum of squares (walk-forward t-values)"""
    out = np.zeros((len(cfgs), len(WINS), 3))
    for c in prange(len(cfgs)):
        et, rv, cv, sv, xt, dist, fv, xv = ledger(cfgs[c], days, T, O, Hh, L, C, S, hh, hl, H0, ATRD, SMA20, PREVC, DD0, EMAS, ATR15)
        for w in range(len(WINS)):
            for q in range(len(et)):
                if et[q] >= WINS[w, 0] and et[q] < WINS[w, 1]:
                    out[c, w, 0] += 1; out[c, w, 1] += rv[q]; out[c, w, 2] += rv[q] * rv[q]
    return out


def run_wstats(cfgs, wins): return wstats(np.asarray(cfgs, dtype=np.float64), DAYS, np.asarray(wins, dtype=np.int64), *ARGS)
