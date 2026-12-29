"""Two Down Days engine (PLAN.md). Daily 15:55 New York decisions from the US100.h20 M1 bars; stop checks on M1 bid lows."""
import itertools, os
from datetime import datetime, timezone, date, timedelta
from pathlib import Path
import numpy as np
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
BIN = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxOOS/US100_hyb2020_m1.bin'
SWAP, POINT, NOTIONAL = 7.1021, 0.01, 100000.0
SPACE = dict(DEC=(900, 930, 955), N=(1, 2, 3), DEF=('C2C', 'RED'), DROP=(0.0, 0.01, 0.02), H=(1, 2, 3, 4, 5, 7), EARLY=(0, 1), TREND=(0, 200, 50), STOP=(0, 3, 5), TP=(0, 2, 4), TRAIL=(0, 2, 3), WKND=(0, 1))
KEYS = list(SPACE)
RAW = dict(DEC=955, N=2, DEF='C2C', DROP=0.0, H=3, EARLY=0, TREND=0, STOP=0, TP=0, TRAIL=0, WKND=0)


def _ny_off(t):
    y = np.array([datetime.fromtimestamp(int(x), timezone.utc).year for x in t[::100000]]); out = np.full(len(t), -5 * 3600, np.int64)
    for yr in range(2019, 2028):
        def nth_sun(m, n):
            d = date(yr, m, 1); d += timedelta(days=(6 - d.weekday()) % 7); return d + timedelta(days=7 * (n - 1))
        on = datetime(*nth_sun(3, 2).timetuple()[:3], 7, tzinfo=timezone.utc).timestamp(); off = datetime(*nth_sun(11, 1).timetuple()[:3], 6, tzinfo=timezone.utc).timestamp()
        out[(t >= on) & (t < off)] = -4 * 3600
    return out


class Data:
    def __init__(self, t0='2019-12-01', t1='2026-12-25', dec_min=955):
        a = np.fromfile(BIN, dtype=DT); a = a[(a['t'] >= datetime.fromisoformat(t0).replace(tzinfo=timezone.utc).timestamp()) & (a['t'] < datetime.fromisoformat(t1).replace(tzinfo=timezone.utc).timestamp())]
        self.t, self.o, self.h, self.l, self.s = a['t'], a['o'], a['h'], a['l'], a['s']; ny = a['t'] + _ny_off(a['t']); day = ny // 86400; mins = (ny % 86400) // 60
        wd = (day + 3) % 7   # 0 = Monday
        dec = np.where((mins >= dec_min) & (mins < dec_min + 5) & (wd < 5))[0]; dec = dec[np.r_[True, day[dec][1:] != day[dec][:-1]]]
        op = np.where((mins >= 570) & (mins < 575))[0]; op = op[np.r_[True, day[op][1:] != day[op][:-1]]]; o930 = dict(zip(day[op].tolist(), a['o'][op].tolist()))
        self.idx = dec; self.day = day[dec]; self.P = a['o'][dec]; self.ask = self.P + a['s'][dec] * POINT; self.wd = wd[dec]
        self.date = [date(1970, 1, 1) + timedelta(days=int(d)) for d in self.day]; self.epoch = a['t'][dec]
        self.O930 = np.array([o930.get(int(d), np.nan) for d in self.day]); n = len(self.P)
        wk = np.array([d.isocalendar()[:2] for d in self.date]); self.last_of_week = np.r_[np.any(wk[1:] != wk[:-1], axis=1), True]
        dP = np.r_[np.nan, np.diff(self.P)]; self.up = dP > 0; self.c2c = dP < 0; self.red = self.P < self.O930
        self.atr = np.array([np.nanmean(np.abs(dP[max(1, k - 13):k + 1])) if k >= 1 else np.nan for k in range(n)])
        self.sma = {L: np.array([self.P[k - L + 1:k + 1].mean() if k >= L - 1 else np.nan for k in range(n)]) for L in (50, 200)}
        self.dayno = self.day; self.nyday_of_bar = day


def run(D, c, a='2020-01-02', z='2026-12-24'):
    """-> list of trades (dict: k_in, k_out, op epoch, cl epoch, r, swap_r)"""
    t0 = datetime.fromisoformat(a).replace(tzinfo=timezone.utc).timestamp(); t1 = datetime.fromisoformat(z).replace(tzinfo=timezone.utc).timestamp()
    down = D.c2c if c['DEF'] == 'C2C' else D.red; N, H = c['N'], c['H']; out = []; n = len(D.P); k = 0
    while k < n:
        if D.epoch[k] < t0 or D.epoch[k] >= t1 or k < max(N, 1): k += 1; continue
        ok = all(down[k - i] for i in range(N)) and (c['DROP'] == 0 or D.P[k] / D.P[k - N] - 1 <= -c['DROP'])
        if ok and c['TREND']: ok = D.P[k] > D.sma[c['TREND']][k]
        if ok and c['WKND'] and D.last_of_week[k]: ok = False
        if ok and c['STOP'] and not np.isfinite(D.atr[k]): ok = False
        if not ok: k += 1; continue
        ent = D.ask[k]; lots = np.floor(NOTIONAL / ent / 0.01 + 1e-9) * 0.01; stop = ent - c['STOP'] * D.atr[k] if c['STOP'] else -np.inf
        tp = ent + c['TP'] * D.atr[k] if c['TP'] else np.inf; tr_k = c['TRAIL'] * D.atr[k] if c['TRAIL'] else 0.0; hw = -np.inf
        if (c['TP'] or c['TRAIL']) and not np.isfinite(D.atr[k]): k += 1; continue
        j = k + 1; ex = None; intr = c['STOP'] or c['TP'] or c['TRAIL']
        while j < n:
            if intr:
                a_, b_ = D.idx[j - 1], D.idx[j]; sl_ = D.l[a_:b_]; sh_ = D.h[a_:b_]
                st = np.full(len(sl_), stop)
                if tr_k:
                    pm = np.maximum.accumulate(np.r_[hw, sh_[:-1]]); st = np.maximum(st, pm - tr_k); hw = max(hw, sh_.max())
                hs = np.nonzero(sl_ <= st)[0]; ht = np.nonzero(sh_ >= tp)[0]; iS = hs[0] if len(hs) else 10 ** 9; iT = ht[0] if len(ht) else 10 ** 9
                if iS < 10 ** 9 and iS <= iT:
                    b = a_ + iS; px = min(D.o[b], st[iS]) if b > D.idx[k] else st[iS]; ex = (j, px, D.t[b], D.nyday_of_bar[b]); break
                if iT < 10 ** 9:
                    b = a_ + iT; px = max(D.o[b], tp) if b > D.idx[k] else tp; ex = (j, px, D.t[b], D.nyday_of_bar[b]); break
            if j - k >= H or (c['EARLY'] and D.up[j]) or (c['WKND'] and D.last_of_week[j]) or D.epoch[j] >= t1:
                ex = (j, D.P[j], D.epoch[j], D.day[j]); break
            j += 1
        if ex is None: break
        jj, px, te, dy = ex; nights = int(dy - D.day[k]); sw = lots * SWAP * nights
        out.append(dict(k_in=k, k_out=jj, op=int(D.epoch[k]), cl=int(te), r=((px - ent) * lots - sw) / 1000.0, swap_r=sw / 1000.0, stop=px != D.P[jj]))
        k = jj if (px == D.P[jj] and te == D.epoch[jj]) else jj + 1   # exit at a decision: that decision can open a new trade
    return out


def stats(tr, a=None, z=None):
    if a: ta = datetime.fromisoformat(a).replace(tzinfo=timezone.utc).timestamp(); tz = datetime.fromisoformat(z).replace(tzinfo=timezone.utc).timestamp(); tr = [x for x in tr if ta <= x['op'] < tz]
    if not tr: return dict(trades=0, R=0.0, PF=None, DD=0.0, RDD=0.0, win=0.0)
    r = np.array([x['r'] for x in tr]); eq = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq])); g = r[r > 0].sum(); l = -r[r < 0].sum()
    return dict(trades=len(r), R=round(float(r.sum()), 2), PF=round(float(g / l), 3) if l else None, DD=round(dd, 2), RDD=round(float(r.sum()) / dd, 3) if dd else 99.0, win=round(100 * float((r > 0).mean()), 1))


def configs():
    for v in itertools.product(*SPACE.values()):
        c = dict(zip(KEYS, v))
        if c['EARLY'] and c['H'] == 1: continue
        yield c


def key(c): return '|'.join(f'{k}={c[k]}' for k in KEYS)


def neighbours(c):
    out = []
    for k in KEYS:
        vals = SPACE[k]; i = vals.index(c[k])
        for j in (i - 1, i + 1):
            if 0 <= j < len(vals):
                d = dict(c, **{k: vals[j]})
                if not (d['EARLY'] and d['H'] == 1): out.append(d)
    return out
