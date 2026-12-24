"""Day grid of the read-only Exness DE30 M1 export on the Frankfurt clock (PLAN.md): minutes 07:00-22:00 local, bid OHLC + spread (price units), ATR14(M15) known at each minute,
D1 (UTC) trend flags for EMA 10/20/50 (yesterday's close vs EMA). -> grid.npz"""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; POINT = 0.1   # DE30 digits 1 (MT5 fills = bar open + spread x 0.1)
m = np.load(H.parent / 'DE40 Turnaround Tuesday Raw 2026-12-21/bars/DE30_m1.npy'); t = m[:, 0].astype(np.int64)
def last_sun(y, mo): d = date(y, mo, 31); return datetime(y, mo, d.day - (d.weekday() + 1) % 7, 1, tzinfo=timezone.utc).timestamp()
yrs = {y: (last_sun(y, 3), last_sun(y, 10)) for y in range(2019, 2028)}
ty = np.array([datetime.fromtimestamp(int(x), timezone.utc).year for x in t[::1]]) if False else None
years = (t // 86400 * 0)  # placeholder
yy = np.array([datetime.fromtimestamp(int(x), timezone.utc).year for x in t[::1440]]).repeat(1440)[:len(t)] if False else None
Y = np.array([datetime(1970, 1, 1) + timedelta(seconds=int(x)) for x in t[::500]])  # noqa (not used)
year_of = np.vectorize(lambda x: datetime.fromtimestamp(int(x), timezone.utc).year)(t[::1])
dst = np.array([yrs[y][0] <= x < yrs[y][1] for x, y in zip(t, year_of)])
loc = t + np.where(dst, 7200, 3600)
# M15 ATR (UTC-aligned bars; local offsets are whole hours) known from the minute after each M15 bar closes
k15 = t // 900; idx = np.r_[0, np.nonzero(np.diff(k15))[0] + 1]; ends = np.r_[idx[1:], len(t)]
h15 = np.maximum.reduceat(m[:, 2], idx); l15 = np.minimum.reduceat(m[:, 3], idx); c15 = m[ends - 1, 4]
tr = np.maximum(h15 - l15, np.maximum(abs(h15 - np.r_[c15[0], c15[:-1]]), abs(l15 - np.r_[c15[0], c15[:-1]]))); tr[0] = h15[0] - l15[0]
atr = np.convolve(tr, np.ones(14) / 14, 'full')[:len(tr)]; atr[:13] = np.nan
atr_close_epoch = (k15[idx] + 1) * 900                 # value usable from this epoch (bar closed)
# D1 UTC closes and EMA trend for the NEXT day
kd = t // 86400; di = np.r_[np.nonzero(np.diff(kd))[0], len(t) - 1]; dclose = m[di, 4]; dday = kd[di]
trend = {}
for n in (10, 20, 50):
    e = np.empty(len(dclose)); e[0] = dclose[0]; a = 2 / (n + 1)
    for i in range(1, len(e)): e[i] = dclose[i] * a + e[i - 1] * (1 - a)
    trend[n] = dict(zip(dday.tolist(), np.sign(dclose - e).tolist()))
# grid
L0, L1 = 420, 1320; NM = L1 - L0
lday = loc // 86400; lmin = (loc % 86400) // 60
days = sorted(set(lday[(lday >= (date(2020, 1, 1) - date(1970, 1, 1)).days)].tolist()))
pos = {d: i for i, d in enumerate(days)}; G = np.full((len(days), NM, 5), np.nan, np.float32); A = np.full((len(days), NM), np.nan, np.float32)
sel = np.nonzero((lmin >= L0) & (lmin < L1) & np.isin(lday, days))[0]
r = np.array([pos[d] for d in lday[sel]]); c = lmin[sel] - L0
G[r, c, 0], G[r, c, 1], G[r, c, 2], G[r, c, 3] = m[sel, 1], m[sel, 2], m[sel, 3], m[sel, 4]; G[r, c, 4] = m[sel, 6] * POINT
j = np.searchsorted(atr_close_epoch, t[sel], 'right') - 1; A[r, c] = np.where(j >= 0, atr[np.maximum(j, 0)], np.nan)
TR = np.zeros((len(days), 3), np.int8)
for q, d in enumerate(days):
    utc_prev = [x for x in (d - 1, d - 2, d - 3, d - 4) if x in trend[20]]
    if utc_prev: TR[q] = [trend[n][utc_prev[0]] for n in (10, 20, 50)]
DOW = np.array([(date(1970, 1, 1) + timedelta(days=d)).weekday() for d in days], np.int8)
np.savez_compressed(H / 'grid.npz', G=G, A=A, TR=TR, DOW=DOW, days=np.array([(date(1970, 1, 1) + timedelta(days=d)).isoformat() for d in days]), L0=L0)
print(len(days), days and (date(1970, 1, 1) + timedelta(days=days[0])), (date(1970, 1, 1) + timedelta(days=days[-1])), np.isnan(G[:, 120:600, 0]).mean())
