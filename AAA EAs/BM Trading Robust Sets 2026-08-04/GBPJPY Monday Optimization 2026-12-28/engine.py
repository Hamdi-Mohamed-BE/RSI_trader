"""GBPJPY time-window engine (PLAN.md): per New York day a 00:00-17:00 minute matrix of M1 bid open/high/low + spread; one config = vectorised over all days."""
import importlib.util, itertools, os, sys
from datetime import datetime, timezone, date, timedelta
from pathlib import Path
import numpy as np
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
BIN = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2/GBPJPY_m1.bin'
POINT, COM_R, NM = 0.001, 0.004, 1020
SPACE = dict(DAYS=('MON', 'ALL'), ENT=(0, 120, 180, 240, 300, 360, 480), EXIT=(600, 720, 840, 960, 1015), SL=('0', 'P0.25', 'P0.5', 'P1.0', 'A1', 'A2'),
             TP=(0, 1, 2, 3), TRAIL=(0, 0.5, 1.0), BE=(0, 1))
KEYS = list(SPACE); RAW = dict(DAYS='MON', ENT=240, EXIT=960, SL='0', TP=0, TRAIL=0, BE=0)
_s = importlib.util.spec_from_file_location('ndd_engine', Path(__file__).resolve().parent.parent / 'Nasdaq Two Down Days Optimization 2026-12-28/engine.py')
_m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m); _ny_off = _m._ny_off


class Data:
    def __init__(self):
        a = np.fromfile(BIN, dtype=DT); a = a[a['t'] >= datetime(2019, 11, 1, tzinfo=timezone.utc).timestamp()]
        ny = a['t'] + _ny_off(a['t']); day = ny // 86400; mins = (ny % 86400) // 60
        days = np.unique(day); wd = (days + 3) % 7; days = days[wd < 5]; pos = {int(d): i for i, d in enumerate(days)}
        nd = len(days); O = np.full((nd, NM), np.nan); Hh = O.copy(); L = O.copy(); S = O.copy(); T = np.zeros((nd, NM), np.int64)
        m = (mins < NM) & np.isin(day, days); r = np.array([pos[int(d)] for d in day[m]]); c = mins[m]
        O[r, c] = a['o'][m]; Hh[r, c] = a['h'][m]; L[r, c] = a['l'][m]; S[r, c] = a['s'][m]; T[r, c] = a['t'][m]
        # daily range per NY day (all bars), vectorised
        order = np.argsort(day, kind='stable'); dd = day[order]; hh = a['h'][order]; ll = a['l'][order]; bnd = np.r_[0, np.nonzero(np.diff(dd))[0] + 1, len(dd)]
        ud = dd[bnd[:-1]]; dr = np.array([hh[bnd[i]:bnd[i + 1]].max() - ll[bnd[i]:bnd[i + 1]].min() for i in range(len(ud))]); rng = dict(zip(ud.tolist(), dr.tolist()))
        wk = [int(d) for d in ud if (d + 3) % 7 < 5]; rv = np.array([rng[d] for d in wk]); atr = {}
        for i, d in enumerate(wk): atr[d] = rv[max(0, i - 14):i].mean() if i >= 14 else np.nan
        self.days = days; self.wd = (days + 3) % 7; self.O, self.H, self.L, self.S, self.T = O, Hh, L, S, T; self.atr = np.array([atr.get(int(d), np.nan) for d in days])
        self.date = [date(1970, 1, 1) + timedelta(days=int(d)) for d in days]


def first_col(M, c0, late=5):
    """per row the first column >= c0 (< c0+late) with a bar, -1 if none"""
    w = ~np.isnan(M[:, c0:c0 + late]); has = w.any(1); return np.where(has, c0 + w.argmax(1), -1)


def run(D, c, a='2020-01-01', z='2026-12-29'):
    da = (datetime.fromisoformat(a).date() - date(1970, 1, 1)).days; dz = (datetime.fromisoformat(z).date() - date(1970, 1, 1)).days
    rows = np.nonzero((D.days >= da) & (D.days < dz) & ((D.wd == 0) if c['DAYS'] == 'MON' else True))[0]
    e = first_col(D.O[rows], c['ENT']); x = first_col(D.O[rows], c['EXIT']); ok = (e >= 0) & (x > e); rows, e, x = rows[ok], e[ok], x[ok]
    if c['SL'] != '0' or c['TRAIL']: ok = np.isfinite(D.atr[rows]); rows, e, x = rows[ok], e[ok], x[ok]
    n = len(rows); ent = D.O[rows, e] + D.S[rows, e] * POINT; ex = D.O[rows, x].copy(); ext = D.T[rows, x].copy(); atr = D.atr[rows]
    if c['SL'] == '0': dist = np.full(n, np.nan)
    elif c['SL'][0] == 'P': dist = ent * float(c['SL'][1:]) / 100
    else: dist = atr * float(c['SL'][1:])
    if c['SL'] != '0' or c['TRAIL']:
        W = int((x - e).max()); cols = e[:, None] + np.arange(W)[None, :]; valid = cols < x[:, None]; cols = np.minimum(cols, NM - 1)
        Hm = np.where(valid, D.H[rows[:, None], cols], np.nan); Lm = np.where(valid, D.L[rows[:, None], cols], np.nan); Om = np.where(valid, D.O[rows[:, None], cols], np.nan)
        Tm = D.T[rows[:, None], cols]
        cm = np.fmax.accumulate(np.where(np.isnan(Hm), -np.inf, Hm), axis=1); prev = np.c_[np.full(n, -np.inf), cm[:, :-1]]   # highest bid before this bar
        stop = np.where(np.isnan(dist), -np.inf, ent - dist)[:, None] * np.ones((1, W))
        if c['BE'] and c['SL'] != '0': stop = np.where(prev >= (ent + dist)[:, None], np.maximum(stop, ent[:, None]), stop)
        if c['TRAIL']: stop = np.maximum(stop, prev - (c['TRAIL'] * atr)[:, None])
        hitS = Lm <= stop; tp = (ent + c['TP'] * dist)[:, None] if (c['TP'] and c['SL'] != '0') else np.full((n, 1), np.inf); hitT = (Hm >= tp) & ~hitS
        anyS = hitS.any(1); anyT = hitT.any(1); iS = np.where(anyS, hitS.argmax(1), W + 1); iT = np.where(anyT, hitT.argmax(1), W + 1)
        r_ = np.arange(n); useS = anyS & (iS <= iT); useT = anyT & (iT < iS)
        sp = np.minimum(Om[r_, np.minimum(iS, W - 1)], stop[r_, np.minimum(iS, W - 1)]); tpv = np.maximum(Om[r_, np.minimum(iT, W - 1)], tp[:, 0])
        ex = np.where(useS, sp, np.where(useT, tpv, ex)); ext = np.where(useS, Tm[r_, np.minimum(iS, W - 1)], np.where(useT, Tm[r_, np.minimum(iT, W - 1)], ext))
    r = (ex - ent) / ent * 100 - COM_R
    return dict(day=D.days[rows], op=D.T[rows, e], cl=ext, r=r)


def stats(tr, a=None, z=None):
    r = tr['r']; op = tr['op']
    if a: m = (op >= datetime.fromisoformat(a).replace(tzinfo=timezone.utc).timestamp()) & (op < datetime.fromisoformat(z).replace(tzinfo=timezone.utc).timestamp()); r = r[m]
    if len(r) == 0: return dict(trades=0, R=0.0, PF=None, DD=0.0, RDD=0.0, win=0.0)
    eq = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq])); g = r[r > 0].sum(); l = -r[r < 0].sum()
    return dict(trades=int(len(r)), R=round(float(r.sum()), 3), PF=round(float(g / l), 3) if l else None, DD=round(dd, 3), RDD=round(float(r.sum()) / dd, 3) if dd else 99.0, win=round(100 * float((r > 0).mean()), 1))


def valid(c): return not ((c['SL'] == '0' and (c['TP'] or c['BE'])))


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
