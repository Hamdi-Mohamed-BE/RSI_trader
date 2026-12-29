"""Gold NightFollow engine (PLAN.md)."""
import importlib.util, itertools, os
from datetime import datetime, timezone, date, timedelta
from pathlib import Path
import numpy as np
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
CF = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files'
POINT, NM = 0.001, 1020
SPACE = dict(REF=(840, 960, 1015), ENT=(120, 300, 480, 570), EXIT=(720, 840, 960, 1015), MODE=('F', 'X'), SIDE=('B', 'L', 'S'), MOVE=(0.0, 0.002, 0.005),
             SL=('P0.5', 'P1.0', 'P1.5', 'A1'), TP=(0, 1, 2), TRAIL=(0, 1), BE=(0, 1), DAYS=('ALL', 'NOMON'))
KEYS = list(SPACE); RAW = dict(REF=960, ENT=480, EXIT=960, MODE='F', SIDE='B', MOVE=0.0, SL='P1.0', TP=0, TRAIL=0, BE=0, DAYS='ALL')
_s = importlib.util.spec_from_file_location('ndd', Path(__file__).resolve().parent.parent / 'Nasdaq Two Down Days Optimization 2026-12-28/engine.py')
_m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m); _ny_off = _m._ny_off
IND = {'E5_20': (5, 'ema', 20), 'E5_50': (5, 'ema', 50), 'E15_20': (15, 'ema', 20), 'E15_50': (15, 'ema', 50), 'E60_20': (60, 'ema', 20), 'E60_50': (60, 'ema', 50), 'E5_120': (5, 'ema', 120), 'A15': (15, 'atr', 14)}


def _indicator(t, h, l, c, tf, kind, per):
    """value of the last CLOSED tf-minute bar, mapped to every M1 bar (no look-ahead)"""
    b = t // (60 * tf); ub, first = np.unique(b, return_index=True); last = np.r_[first[1:] - 1, len(b) - 1]
    C = c[last]; Hh = np.maximum.reduceat(h, first); Ll = np.minimum.reduceat(l, first)
    if kind == 'ema':
        k = 2 / (per + 1); v = np.empty(len(C)); v[0] = C[0]
        for i in range(1, len(C)): v[i] = v[i - 1] + k * (C[i] - v[i - 1])
    else:
        pc = np.r_[C[0], C[:-1]]; tr = np.maximum(Hh, pc) - np.minimum(Ll, pc); cs = np.cumsum(np.r_[0, tr]); v = np.full(len(C), np.nan); v[per - 1:] = (cs[per:] - cs[:-per]) / per
    idx = np.searchsorted(ub, b) - 1; out = np.where(idx >= 0, v[np.maximum(idx, 0)], np.nan); return out


T21a, T21b = datetime(2021, 1, 1, tzinfo=timezone.utc).timestamp(), datetime(2022, 1, 1, tzinfo=timezone.utc).timestamp()


class Data:
    def __init__(self):
        f = np.fromfile(CF / 'CalyxFTMO2/XAUUSD_m1.bin', dtype=DT); d = np.fromfile(CF / 'CalyxOOS/XAUUSD_duka2021_m1.bin', dtype=DT)
        a = np.concatenate([f[(f['t'] < T21a) | (f['t'] >= T21b)], d[(d['t'] >= T21a - 3 * 86400) & (d['t'] < T21b)]])
        a = a[np.argsort(a['t'], kind='stable')]; a = a[np.r_[True, a['t'][1:] != a['t'][:-1]]]
        # 2020-12-28..31 come from FTMO in the native FTM2 run; the native D21 run starts 2021-01-01 with Dukascopy refs -> use Dukascopy from 2020-12-29 for the 2021 refs
        a = a[a['t'] >= datetime(2019, 11, 1, tzinfo=timezone.utc).timestamp()]
        ny = a['t'] + _ny_off(a['t']); day = ny // 86400; mins = (ny % 86400) // 60
        days = np.unique(day); days = days[(days + 3) % 7 < 5]; pos = {int(x): i for i, x in enumerate(days)}
        nd = len(days); O = np.full((nd, NM), np.nan); H = O.copy(); L = O.copy(); S = O.copy(); T = np.zeros((nd, NM), np.int64)
        m = (mins < NM) & np.isin(day, days); r = np.array([pos[int(x)] for x in day[m]]); c = mins[m]
        O[r, c] = a['o'][m]; H[r, c] = a['h'][m]; L[r, c] = a['l'][m]; S[r, c] = a['s'][m]; T[r, c] = a['t'][m]
        order = np.argsort(day, kind='stable'); dd = day[order]; hh = a['h'][order]; ll = a['l'][order]; bnd = np.r_[0, np.nonzero(np.diff(dd))[0] + 1, len(dd)]
        ud = dd[bnd[:-1]]; rng = dict(zip(ud.tolist(), [hh[bnd[i]:bnd[i + 1]].max() - ll[bnd[i]:bnd[i + 1]].min() for i in range(len(ud))]))
        rv = np.array([rng.get(int(x), np.nan) for x in days]); self.atr = np.array([np.nanmean(rv[max(0, i - 14):i]) if i >= 14 else np.nan for i in range(nd)])
        self.days, self.wd, self.O, self.H, self.L, self.S, self.T = days, (days + 3) % 7, O, H, L, S, T
        self.ft, self.fo, self.fh, self.fl = (np.ascontiguousarray(a[k_]) for k_ in ('t', 'o', 'h', 'l')); self.fs = np.ascontiguousarray(a['s']).astype(float) * POINT
        self.fc = np.ascontiguousarray(a['c']); self.fday = np.ascontiguousarray(day); self.find = {}; self.ind = {}
        for nm, (tf, kind, per) in IND.items():
            v = _indicator(self.ft, self.fh, self.fl, self.fc, tf, kind, per); self.find[nm] = v; M = np.full((nd, NM), np.nan); M[r, c] = v[m]; self.ind[nm] = M


def first_col(M, c0, late=5):
    w = ~np.isnan(M[:, c0:c0 + late]); return np.where(w.any(1), c0 + w.argmax(1), -1)


def run(D, c, a='2020-01-01', z='2026-12-29'):
    da = (date.fromisoformat(a) - date(1970, 1, 1)).days; dz = (date.fromisoformat(z) - date(1970, 1, 1)).days
    rc = first_col(D.O, c['REF']); refp = np.where(rc >= 0, D.O[np.arange(len(D.days)), np.maximum(rc, 0)], np.nan)
    prev = np.r_[np.nan, refp[:-1]]   # reference of the previous trading-day row (native: the last 16:00 seen, Friday for Monday)
    # carry the last valid reference forward (a missing 16:00 bar -> the native EA keeps the older reference)
    last = np.nan; prv = np.empty(len(prev))
    for i in range(len(prev)):
        if not np.isnan(prev[i]): last = prev[i]
        prv[i] = last
    rows = np.nonzero((D.days >= da) & (D.days < dz) & ((D.wd != 0) if c['DAYS'] == 'NOMON' else True))[0]
    e = first_col(D.O[rows], c['ENT']); x = first_col(D.O[rows], c['EXIT'])
    # no exit bar that day (holiday early close): the native EA keeps the trade to the next trading day's exit time and skips that day's entry
    hold = (e >= 0) & (x < 0) & np.isfinite(prv[rows]); HO = []
    for rr, ee in zip(rows[hold], e[hold]):
        r2 = rr + 1
        while r2 < len(D.days) and first_col(D.O[r2:r2 + 1], c['EXIT'])[0] < 0 and r2 < rr + 5: r2 += 1
        if r2 >= len(D.days): continue
        x2 = first_col(D.O[r2:r2 + 1], c['EXIT'])[0]
        if x2 < 0: continue
        HO.append((rr, ee, r2, x2))
    blocked = {h[2] for h in HO}
    ok = (e >= 0) & (x > e) & np.isfinite(prv[rows]) & ~np.isin(rows, list(blocked)); rows, e, x = rows[ok], e[ok], x[ok]
    bid = D.O[rows, e]; ref = prv[rows]; mv = bid / ref - 1; sign = np.sign(mv) * (1 if c['MODE'] == 'F' else -1)
    ok = (sign != 0) & (np.abs(mv) >= c['MOVE'] - 1e-12)
    if c['SIDE'] == 'L': ok &= sign > 0
    if c['SIDE'] == 'S': ok &= sign < 0
    if c['SL'][0] == 'A': ok &= np.isfinite(D.atr[rows])
    rows, e, x, sign = rows[ok], e[ok], x[ok], sign[ok]; n = len(rows)
    if n == 0: return dict(op=np.zeros(0, np.int64), r=np.zeros(0), day=np.zeros(0, np.int64), cl=np.zeros(0, np.int64), side=np.zeros(0))
    sp = D.S[rows, e] * POINT; ent = np.where(sign > 0, D.O[rows, e] + sp, D.O[rows, e])
    dist = ent * float(c['SL'][1:]) / 100 if c['SL'][0] == 'P' else D.atr[rows] * float(c['SL'][1:])
    W = int((x - e).max()); cols = e[:, None] + np.arange(W)[None, :]; valid = cols < x[:, None]; cols = np.minimum(cols, NM - 1); R_ = rows[:, None]
    Sp = np.where(valid, D.S[R_, cols], np.nan) * POINT
    Hm = np.where(valid, D.H[R_, cols], np.nan); Lm = np.where(valid, D.L[R_, cols], np.nan); Om = np.where(valid, D.O[R_, cols], np.nan); Tm = D.T[R_, cols]
    s = sign[:, None]
    fav = np.where(s > 0, Hm, -(Lm + Sp))            # favourable extreme in signed price (long: bid high; short: -ask low)
    adv = np.where(s > 0, Lm, -(Hm + Sp))            # adverse extreme in signed price (long: bid low; short: -ask high)
    opn = np.where(s > 0, Om, -(Om + np.nan_to_num(Sp)))  # signed open at the exit side
    se = np.where(sign > 0, ent, -ent)[:, None]; dd_ = dist[:, None]
    cm = np.fmax.accumulate(np.where(np.isnan(fav), -np.inf, fav), axis=1); best_prev = np.c_[np.full(n, -np.inf), cm[:, :-1]]
    stop = np.broadcast_to(se - dd_, (n, W)).copy()
    if c['BE']: stop = np.where(best_prev >= se + c['BE'] * dd_, np.maximum(stop, se), stop)
    if c.get('TRAIL'): stop = np.maximum(stop, best_prev - c['TRAIL'] * dd_)
    if c.get('TT', 'none') != 'none':
        act = best_prev >= se + c.get('TA', 0) * dd_; tt = c['TT']
        if tt[0] == 'R': cand = best_prev - float(tt[1:]) * dd_
        elif tt[:2] == 'DA': cand = best_prev - float(tt[2:]) * D.atr[rows][:, None]
        elif tt[:2] == 'MA': cand = best_prev - float(tt[2:]) * np.where(valid, D.ind['A15'][R_, cols], np.nan)
        else:
            ev = np.where(valid, D.ind[tt][R_, cols], np.nan); sev = np.where(s > 0, ev, -ev); cand = np.where(sev < opn, sev, -np.inf)
        stop = np.where(act & np.isfinite(cand), np.maximum(stop, cand), stop)
    tp = se + c['TP'] * dd_ if c['TP'] else np.full((n, 1), np.inf)
    hitS = adv <= stop; hitT = (fav >= tp) & ~hitS
    anyS = hitS.any(1); anyT = hitT.any(1); iS = np.where(anyS, hitS.argmax(1), W + 1); iT = np.where(anyT, hitT.argmax(1), W + 1)
    r_ = np.arange(n); useS = anyS & (iS <= iT); useT = anyT & (iT < iS); jS = np.minimum(iS, W - 1); jT = np.minimum(iT, W - 1)
    stp = np.where(jS == 0, stop[r_, jS], np.minimum(opn[r_, jS], stop[r_, jS])); tpp = np.where(jT == 0, tp[r_ if c['TP'] else 0, 0], np.maximum(opn[r_, jT], tp[r_ if c['TP'] else 0, 0]))
    xb = D.O[rows, x]; xs = D.S[rows, x] * POINT; exs = np.where(sign > 0, xb, -(xb + xs))
    exitp = np.where(useS, stp, np.where(useT, tpp, exs)); clt = np.where(useS, Tm[r_, jS], np.where(useT, Tm[r_, jT], D.T[rows, x]))
    r = (exitp - se[:, 0]) / dist - 0.06 / dist
    out = dict(op=D.T[rows, e], cl=clt, r=r, day=D.days[rows], side=sign)
    extra = [_hold(D, c, rr, ee, r2, x2, prv) for rr, ee, r2, x2 in HO]; extra = [q for q in extra if q is not None]
    if extra:
        for k_, j_ in (('op', 0), ('cl', 1), ('r', 2), ('day', 3), ('side', 4)): out[k_] = np.r_[out[k_], [q[j_] for q in extra]]
        o_ = np.argsort(out['op'], kind='stable'); out = {k_: v[o_] for k_, v in out.items()}
    return out


def _hold(D, c, rr, ee, r2, x2, prv):
    bid = D.O[rr, ee]; ref = prv[rr]; mv = bid / ref - 1; sign = np.sign(mv) * (1 if c['MODE'] == 'F' else -1)
    if sign == 0 or abs(mv) < c['MOVE'] - 1e-12 or (c['SIDE'] == 'L' and sign < 0) or (c['SIDE'] == 'S' and sign > 0): return None
    if c['SL'][0] == 'A' and not np.isfinite(D.atr[rr]): return None
    i0 = int(np.searchsorted(D.ft, D.T[rr, ee])); i1 = int(np.searchsorted(D.ft, D.T[r2, x2]))
    sp = D.fs[i0]; ent = D.fo[i0] + sp if sign > 0 else D.fo[i0]; dist = ent * float(c['SL'][1:]) / 100 if c['SL'][0] == 'P' else D.atr[rr] * float(c['SL'][1:])
    se = ent if sign > 0 else -ent; stop = se - dist; best = -np.inf; tp = se + c['TP'] * dist if c['TP'] else np.inf
    for i in range(i0, i1):
        h, l, o, spd = D.fh[i], D.fl[i], D.fo[i], D.fs[i]
        fav = h if sign > 0 else -(l + spd); adv = l if sign > 0 else -(h + spd); opn = o if sign > 0 else -(o + spd)
        st = stop
        if c['BE'] and best >= se + c['BE'] * dist: st = max(st, se)
        if c.get('TRAIL'): st = max(st, best - c['TRAIL'] * dist)
        tt = c.get('TT', 'none')
        if tt != 'none' and best >= se + c.get('TA', 0) * dist:
            if tt[0] == 'R': cd = best - float(tt[1:]) * dist
            elif tt[:2] == 'DA': cd = best - float(tt[2:]) * D.atr[rr]
            elif tt[:2] == 'MA': cd = best - float(tt[2:]) * D.find['A15'][i]
            else:
                ev = D.find[tt][i]; sev = ev if sign > 0 else -ev; cd = sev if sev < opn else -np.inf
            if np.isfinite(cd): st = max(st, cd)
        if adv <= st: px = st if i == i0 else min(opn, st); return (D.ft[i0], D.ft[i], (px - se) / dist - 0.06 / dist, D.days[rr], sign)
        if fav >= tp: px = tp if i == i0 else max(opn, tp); return (D.ft[i0], D.ft[i], (px - se) / dist - 0.06 / dist, D.days[rr], sign)
        best = max(best, fav)
    o = D.fo[i1]; ex = o if sign > 0 else -(o + D.fs[i1])
    return (D.ft[i0], D.ft[i1], (ex - se) / dist - 0.06 / dist, D.days[rr], sign)


stats = None
def _stats(tr, a=None, z=None):
    r = tr['r']; op = tr['op']
    if a: m = (op >= datetime.fromisoformat(a).replace(tzinfo=timezone.utc).timestamp()) & (op < datetime.fromisoformat(z).replace(tzinfo=timezone.utc).timestamp()); r = r[m]
    if len(r) == 0: return dict(trades=0, R=0.0, PF=None, DD=0.0, RDD=0.0, win=0.0)
    eq = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq])); g = r[r > 0].sum(); l = -r[r < 0].sum()
    return dict(trades=int(len(r)), R=round(float(r.sum()), 3), PF=round(float(g / l), 3) if l else None, DD=round(dd, 3), RDD=round(float(r.sum()) / dd, 3) if dd else 99.0, win=round(100 * float((r > 0).mean()), 1))
stats = _stats


def valid(c): return c['ENT'] < c['EXIT']


def configs():
    for v in itertools.product(*SPACE.values()):
        c = dict(zip(KEYS, v))
        if valid(c): yield c


def key(c): return '|'.join(f'{k}={c[k]}' for k in KEYS)


def neighbours(c):
    out = []
    for k in KEYS:
        vals = SPACE[k]; i = vals.index(c[k])
        for j in (i - 1, i + 1):
            if 0 <= j < len(vals):
                d = dict(c, **{k: vals[j]})
                if valid(d): out.append(d)
    return out
