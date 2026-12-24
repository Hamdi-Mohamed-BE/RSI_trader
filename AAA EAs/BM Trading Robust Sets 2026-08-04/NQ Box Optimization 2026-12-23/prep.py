"""Day grid for the engine: trading days (weekday, not an NYSE holiday) 2020-01-02 -> 2026-12-18; minutes 07:00-16:59 NY (600); bid / ask OHLC (NaN = no bar);
per-minute features at each minute's start (last CLOSED bar only): up15 (15m SMA50 vs SMA200: +1 / -1 / 0), uph1 (H1 EMA50 vs EMA200), atr5 (M5 ATR14, simple mean TR).
Per day: early-close flag, RTH daily ATR14 (09:30-16:00 bars), daily trend (prior RTH close vs SMA20 of RTH closes), vol regime (ATR vs its prior-100-day median),
09:30 gap / ATR, box height / ATR medians per box start. -> grid.npz"""
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; RB = H.parent / 'Reels Batch 2026-12-23'; sys.path.insert(0, str(RB))
import replay as RP  # noqa: E402
m = RP.bars('USTEC'); t = m[:, 0].astype(np.int64)


def agg(sec):
    k = t // sec; i0 = np.r_[0, np.nonzero(np.diff(k))[0] + 1]; e0 = np.r_[i0[1:], len(k)] - 1
    return (k[i0] * sec + sec), np.maximum.reduceat(m[:, 2], i0), np.minimum.reduceat(m[:, 3], i0), m[e0, 4]   # close time, h, l, c


def sma(x, n): c = np.cumsum(np.r_[0, x]); o = np.full(len(x), np.nan); o[n - 1:] = (c[n:] - c[:-n]) / n; return o


def ema(x, n):
    a = 2 / (n + 1); o = np.empty(len(x)); o[0] = x[0]
    for i in range(1, len(x)): o[i] = a * x[i] + (1 - a) * o[i - 1]
    o[:n - 1] = np.nan; return o


t15, _, _, c15 = agg(900); s50, s200 = sma(c15, 50), sma(c15, 200); up15 = np.where(np.isnan(s200), 0, np.sign(s50 - s200))
th, _, _, ch = agg(3600); e50, e200 = ema(ch, 50), ema(ch, 200); uph1 = np.where(np.isnan(e200), 0, np.sign(e50 - e200))
t5, h5, l5, c5 = agg(300); tr = np.r_[h5[0] - l5[0], np.maximum.reduce([h5[1:] - l5[1:], abs(h5[1:] - c5[:-1]), abs(l5[1:] - c5[:-1])])]; atr5 = sma(tr, 14)
days = []; d = date(2020, 1, 2)
while d < date(2026, 12, 19):
    if d.weekday() < 5 and d not in RP.HOL: days.append(d)
    d += timedelta(days=1)
D = len(days); G = np.full((D, 600, 8), np.nan); F = np.zeros((D, 600, 3)); early = np.zeros(D, np.int8); dow = np.zeros(D, np.int8); t0 = np.zeros(D)
for i, d in enumerate(days):
    a = RP.ny_ts(d, 7, 0); t0[i] = a; j0, j1 = np.searchsorted(t, a), np.searchsorted(t, a + 600 * 60)
    k = ((t[j0:j1] - a) // 60).astype(int); G[i, k] = m[j0:j1, 1:9]
    T = a + np.arange(600) * 60
    q = np.searchsorted(t15, T, 'right') - 1; F[i, :, 0] = np.where(q >= 0, up15[q], 0)
    q = np.searchsorted(th, T, 'right') - 1; F[i, :, 1] = np.where(q >= 0, uph1[q], 0)
    q = np.searchsorted(t5, T, 'right') - 1; F[i, :, 2] = np.where(q >= 0, atr5[q], np.nan)
    early[i] = RP.early_close(d); dow[i] = d.weekday()
rth = G[:, 150:540]; rh = np.nanmax(rth[:, :, 1], 1); rl = np.nanmin(rth[:, :, 2], 1)
rc = np.array([r[~np.isnan(r[:, 3]), 3][-1] if (~np.isnan(r[:, 3])).any() else np.nan for r in rth]); ro = G[:, 150, 0]
trd = np.r_[rh[0] - rl[0], np.maximum.reduce([rh[1:] - rl[1:], abs(rh[1:] - rc[:-1]), abs(rl[1:] - rc[:-1])])]
datr = np.r_[np.nan, sma(trd, 14)[:-1]]                              # known before today's open
s20 = np.r_[np.nan, sma(rc, 20)[:-1]]; prevc = np.r_[np.nan, rc[:-1]]; dtr = np.where(np.isnan(s20), 0, np.sign(prevc - s20))
med = lambda x, n=100: np.array([np.nanmedian(x[max(0, i - n):i]) if i >= 20 else np.nan for i in range(len(x))])  # noqa: E731
vol = np.where(np.isnan(med(datr)), 0, np.sign(datr - med(datr))); gap = (ro - prevc) / datr
BOXS = (60, 90, 120, 135)    # minute index of 08:00, 08:30, 09:00, 09:15
boxr = np.zeros((D, 4)); boxm = np.zeros((D, 4))
for b, s in enumerate(BOXS):
    hh = np.nanmax(G[:, s:150, 1], 1) - np.nanmin(G[:, s:150, 2], 1); r = hh / datr; boxr[:, b] = r; boxm[:, b] = med(r)
np.savez_compressed(H / 'grid.npz', G=G, F=F, early=early, dow=dow, t0=t0, dtr=dtr, vol=vol, gap=gap, boxr=boxr, boxm=boxm, days=np.array([str(x) for x in days]))
print('days', D, 'missing RTH minutes share', round(float(np.isnan(G[:, 150:540, 0]).mean()), 4))
