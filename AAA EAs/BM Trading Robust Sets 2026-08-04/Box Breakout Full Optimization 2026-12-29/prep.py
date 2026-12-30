"""Day grids (PLAN.md Data). -> grid_NQ.npz, grid_GOLD.npz
G[day, col, 8] = bid o h l c, ask o h l c (NaN = no bar). F[day, col, 11] at each minute's start, last CLOSED bar only:
 0 up15 (15m SMA50 vs SMA200)  1 uph1 (H1 EMA50 vs EMA200)  2 atr5 (M5 ATR14)  3 atr15 (M15 ATR14)  4 E5_20  5 E5_50  6 E5_120  7 E15_20  8 E15_50  9 E60_20  10 E60_50
Per day: early, dow, datr (daily ATR14 known before the day), dtr (prior close vs SMA20), vol (datr vs prior-100-day median), gap (NQ 09:30 gap / datr),
boxr / boxm (box height / datr and its prior-100-day median, per box option)."""
import os, sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; CF = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files'
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
sys.path.insert(0, str(B / 'Reels Batch 2026-12-23')); import replay as RP  # noqa: E402
UTC = timezone.utc; END = datetime(2026, 12, 19, tzinfo=UTC).timestamp()


def ftmo(f, point):
    a = np.fromfile(CF / f, dtype=DT); sp = a['s'] * point
    return np.c_[a['t'], a['o'], a['h'], a['l'], a['c'], a['o'] + sp, a['h'] + sp, a['l'] + sp, a['c'] + sp]


def stitch(parts):   # [(array, from_epoch, to_epoch)]
    m = np.concatenate([p[(p[:, 0] >= a) & (p[:, 0] < b)] for p, a, b in parts]); m = m[np.argsort(m[:, 0], kind='stable')]
    m = m[np.r_[True, m[1:, 0] != m[:-1, 0]]]; return m[m[:, 0] < END]


def agg(t, m, sec):
    k = t // sec; i0 = np.r_[0, np.nonzero(np.diff(k))[0] + 1]; e0 = np.r_[i0[1:], len(k)] - 1
    return k[i0] * sec + sec, np.maximum.reduceat(m[:, 2], i0), np.minimum.reduceat(m[:, 3], i0), m[e0, 4]


def sma(x, n): c = np.cumsum(np.r_[0, x]); o = np.full(len(x), np.nan); o[n - 1:] = (c[n:] - c[:-n]) / n; return o


def ema(x, n):
    a = 2 / (n + 1); o = np.empty(len(x)); o[0] = x[0]
    for i in range(1, len(x)): o[i] = a * x[i] + (1 - a) * o[i - 1]
    o[:n - 1] = np.nan; return o


def atr(h, l, c, n=14):
    tr = np.r_[h[0] - l[0], np.maximum.reduce([h[1:] - l[1:], abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])])]; return sma(tr, n)


def features(m):
    t = m[:, 0].astype(np.int64); out = []
    t15, h15, l15, c15 = agg(t, m, 900); th, hh, lh, ch = agg(t, m, 3600); t5, h5, l5, c5 = agg(t, m, 300)
    s50, s200 = sma(c15, 50), sma(c15, 200); e50, e200 = ema(ch, 50), ema(ch, 200)
    out.append((t15, np.where(np.isnan(s200), 0, np.sign(s50 - s200)))); out.append((th, np.where(np.isnan(e200), 0, np.sign(e50 - e200))))
    out.append((t5, atr(h5, l5, c5))); out.append((t15, atr(h15, l15, c15)))
    for tt, cc, n in ((t5, c5, 20), (t5, c5, 50), (t5, c5, 120), (t15, c15, 20), (t15, c15, 50), (th, ch, 20), (th, ch, 50)): out.append((tt, ema(cc, n)))
    return out


def fill(F, i, T, feats):
    for j, (tt, v) in enumerate(feats):
        q = np.searchsorted(tt, T, 'right') - 1; F[i, :, j] = np.where(q >= 0, v[np.maximum(q, 0)], np.nan if j >= 2 else 0)


def med(x, n=100): return np.array([np.nanmedian(x[max(0, i - n):i]) if i >= 20 else np.nan for i in range(len(x))])


def daily(G, s0, s1, boxes):
    rth = G[:, s0:s1]; rh = np.nanmax(rth[:, :, 1], 1); rl = np.nanmin(rth[:, :, 2], 1)
    rc = np.array([r[~np.isnan(r[:, 3]), 3][-1] if (~np.isnan(r[:, 3])).any() else np.nan for r in rth]); ro = G[:, s0, 0]
    trd = np.r_[rh[0] - rl[0], np.maximum.reduce([rh[1:] - rl[1:], abs(rh[1:] - rc[:-1]), abs(rl[1:] - rc[:-1])])]
    datr = np.r_[np.nan, sma(trd, 14)[:-1]]; s20 = np.r_[np.nan, sma(rc, 20)[:-1]]; prevc = np.r_[np.nan, rc[:-1]]
    dtr = np.where(np.isnan(s20), 0, np.sign(prevc - s20)); md = med(datr); vol = np.where(np.isnan(md), 0, np.sign(datr - md)); gap = (ro - prevc) / datr
    boxr = np.zeros((len(G), len(boxes))); boxm = np.zeros((len(G), len(boxes)))
    for b, (a, z) in enumerate(boxes):
        with np.errstate(all='ignore'): hh = np.nanmax(G[:, a:z, 1], 1) - np.nanmin(G[:, a:z, 2], 1)
        r = hh / datr; boxr[:, b] = r; boxm[:, b] = med(r)
    return datr, dtr, vol, gap, boxr, boxm


def build_nq():
    d = RP.bars('USTEC'); f = ftmo('CalyxFTMO2/US100_m1.bin', 0.01); cut = datetime(2021, 9, 15, tzinfo=UTC).timestamp()
    m = stitch([(d, 0, cut), (f, cut, 1e12)]); t = m[:, 0].astype(np.int64); feats = features(m)
    days = []; x = date(2020, 1, 2)
    while x < date(2026, 12, 19):
        if x.weekday() < 5 and x not in RP.HOL: days.append(x)
        x += timedelta(days=1)
    D = len(days); G = np.full((D, 600, 8), np.nan); F = np.zeros((D, 600, 11)); early = np.zeros(D, np.int8); dow = np.zeros(D, np.int8); t0 = np.zeros(D)
    for i, x in enumerate(days):
        a = RP.ny_ts(x, 7, 0); t0[i] = a; j0, j1 = np.searchsorted(t, a), np.searchsorted(t, a + 600 * 60)
        G[i, ((t[j0:j1] - a) // 60).astype(int)] = m[j0:j1, 1:9]; fill(F, i, a + np.arange(600) * 60, feats); early[i] = RP.early_close(x); dow[i] = x.weekday()
    boxes = [(s, 150) for s in (60, 90, 120, 135)]; datr, dtr, vol, gap, boxr, boxm = daily(G, 150, 540, boxes)
    np.savez_compressed(H / 'grid_NQ.npz', G=G, F=F, early=early, dow=dow, t0=t0, datr=datr, dtr=dtr, vol=vol, gap=gap, boxr=boxr, boxm=boxm, days=np.array([str(x) for x in days]),
                        stitch=np.array(['Dukascopy USTEC bid/ask before 2021-09-15, FTMO US100 after']))
    print('NQ days', D, 'missing RTH share', round(float(np.isnan(G[:, 150:540, 0]).mean()), 4))


def usdst(t):   # by UTC date: 2nd Sunday of March .. 1st Sunday of November (as the EA)
    x = datetime.fromtimestamp(t, UTC).date(); y = x.year
    a = date(y, 3, 1); a += timedelta(days=(6 - a.weekday()) % 7 + 7); b = date(y, 11, 1); b += timedelta(days=(6 - b.weekday()) % 7)
    return a <= x < b


GOLD_STARTS = (5, 65, 125, 185, 245, 305); GOLD_LENS = (60, 120, 180, 240)
GOLD_BOXES = [(s, s + L) for s in GOLD_STARTS for L in GOLD_LENS]


def build_gold():
    f = ftmo('CalyxFTMO2/XAUUSD_m1.bin', 0.001); d = ftmo('CalyxOOS/XAUUSD_duka2021_m1.bin', 0.001)
    a21, b21 = datetime(2021, 1, 1, tzinfo=UTC).timestamp(), datetime(2022, 1, 1, tzinfo=UTC).timestamp()
    m = stitch([(f, 0, a21), (d, a21, b21), (f, b21, 1e12)]); m = m[m[:, 0] >= datetime(2019, 10, 1, tzinfo=UTC).timestamp()]
    t = m[:, 0].astype(np.int64); feats = features(m)
    off = np.array([(3 if usdst(x) else 2) * 3600 for x in range(int(t[0] // 86400 * 86400), int(t[-1]) + 86400, 86400)])
    eet = t + off[(t - t[0] // 86400 * 86400) // 86400]; eday = eet // 86400
    days = [x for x in np.unique(eday) if (x + 3) % 7 < 5 and x >= (date(2020, 1, 1) - date(1970, 1, 1)).days]
    D = len(days); G = np.full((D, 1440, 8), np.nan); F = np.zeros((D, 1440, 11)); t0 = np.zeros(D); dow = np.zeros(D, np.int8)
    for i, x in enumerate(days):
        j0, j1 = np.searchsorted(eday, x), np.searchsorted(eday, x + 1); col = ((eet[j0:j1] - x * 86400) // 60).astype(int); G[i, col] = m[j0:j1, 1:9]
        a = x * 86400 - (3 if usdst(x * 86400 + 43200) else 2) * 3600; t0[i] = a; fill(F, i, a + np.arange(1440) * 60, feats); dow[i] = (x + 3) % 7
    datr, dtr, vol, gap, boxr, boxm = daily(G, 0, 1440, GOLD_BOXES)
    np.savez_compressed(H / 'grid_GOLD.npz', G=G, F=F, early=np.zeros(D, np.int8), dow=dow, t0=t0, datr=datr, dtr=dtr, vol=vol, gap=np.zeros(D), boxr=boxr, boxm=boxm,
                        days=np.array([str(date(1970, 1, 1) + timedelta(days=int(x))) for x in days]), stitch=np.array(['FTMO XAUUSD, 2021 Dukascopy']))
    print('GOLD days', D)


if __name__ == '__main__':
    for a in sys.argv[1:] or ['NQ', 'GOLD']: {'NQ': build_nq, 'GOLD': build_gold}[a]()
