"""Owner 2026-12-31: 4 Instagram reels (spoken rules via saveto.ai), raw MAIN runs on FTMO prices (CalyxFTMO2 M1, UTC, bid + bar spread), 2022-01-03 -> data end
(FTMO gold before 2022 has bad bars; FTMO US100 / US500 start 2021-01). Costs: spread + FTMO commission (gold $3 / lot / side = 0.03 per oz per side; US100 / US500 0).
  R1 tradebydata_en DhlDI43hWeL (Brock, Lakonishok & LeBaron 1992): gold M15, moving-average line; from 18:15 NY (first M15 close) long above / short below, flip at the next
     bar after a close on the other side, close everything 16:45 NY. MA settings only shown on screen -> SMA 50 and SMA 200 (the paper's 1-50 / 1-200 rules) both reported.
     No stop: R = 1% of price.
  R2 DhjUzB7IY1T (Larry Connors "double sevens"): S&P (US500) daily close at 16:00 NY: buy a 7-day lowest close if close > SMA200, sell when the close is the 7-day highest.
     No stop (R = 1% of price). Holds overnight / weekends (FTMO funded would forbid the weekend part).
  R3 Dhjl91iAzpT: EMA 9 crosses above EMA 21 -> long, stop under the last swing low (2-left / 2-right fractal), target 1.5R. Asset / timeframe / hours not said: US100 M5,
     09:30-15:30 NY entries, flat 15:55 NY (ASSUMED). The reel's liquidity-bias and EMA-50 cloud filters are not disclosed (DM) -> only the base rule.
  R4 DhieXzQBsAo (Ryuzo Fukushima): gold 08:00-09:00 London candle up -> buy 09:00, down -> sell; stop at the candle's other end; out 13:00 London.
-> REELS.json"""
import json, os
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; UTC = timezone.utc; F = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2'
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
START = int(datetime(2022, 1, 3, tzinfo=UTC).timestamp())
PT = {'XAUUSD': 0.001, 'US100': 0.01, 'US500': 0.01}; COM = {'XAUUSD': 0.03, 'US100': 0.0, 'US500': 0.0}


def load(sym, warm_days=0):
    r = np.fromfile(F / f'{sym}_m1.bin', dtype=DT); return r[r['t'] >= START - warm_days * 86400]


def nth_sun(y, m, n): x = datetime(y, m, 1, tzinfo=UTC); return x + timedelta(days=(6 - x.weekday()) % 7 + 7 * (n - 1))
def last_sun(y, m): x = datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=UTC) - timedelta(days=1); return x - timedelta(days=(x.weekday() + 1) % 7)
def nyoff(t):
    u = datetime.fromtimestamp(t, UTC); return 4 if nth_sun(u.year, 3, 2) + timedelta(hours=7) <= u < nth_sun(u.year, 11, 1) + timedelta(hours=6) else 5
def lonoff(t):
    u = datetime.fromtimestamp(t, UTC); return 1 if last_sun(u.year, 3) + timedelta(hours=1) <= u < last_sun(u.year, 10) + timedelta(hours=1) else 0
def ny_local(t): return datetime.fromtimestamp(t - nyoff(t) * 3600, UTC)


def bars(r, minutes):   # resample M1 -> N-minute bars keyed on UTC bucket start
    k = r['t'] // (60 * minutes); f = np.r_[True, k[1:] != k[:-1]]; idx = np.flatnonzero(f); e = np.r_[idx[1:], len(r)]
    return dict(t=k[f] * 60 * minutes, o=r['o'][idx], h=np.maximum.reduceat(r['h'], idx), l=np.minimum.reduceat(r['l'], idx), c=r['c'][e - 1], s=r['s'][idx])


def sma(x, n): c = np.cumsum(np.r_[0, x]); out = np.full(len(x), np.nan); out[n - 1:] = (c[n:] - c[:-n]) / n; return out
def ema(x, n):
    a = 2 / (n + 1); e = np.empty(len(x)); e[0] = x[0]
    for i in range(1, len(x)): e[i] = a * x[i] + (1 - a) * e[i - 1]
    return e


def result(trades, nm):
    trades = [q for q in trades if q[0] >= START]
    v = np.array([q[2] for q in trades]); eq = np.cumsum(v); mo = (trades[-1][0] - START) / 86400 / 30.4375
    yrs = {}
    for q in trades: y = datetime.fromtimestamp(q[0], UTC).year; yrs[y] = round(yrs.get(y, 0) + q[2], 1)
    out = dict(trades=len(v), per_month=round(len(v) / mo, 1), per_day=round(len(v) / mo / 21.74, 2), R=round(float(v.sum()), 1),
               PF=round(float(v[v > 0].sum() / -v[v < 0].sum()), 2), win=round(100 * float((v > 0).mean()), 1),
               dd=round(float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()), 1), years=yrs)
    print(nm, out, flush=True); return out


def r1(n):
    sym = 'XAUUSD'; r = load(sym, 30); b = bars(r, 15); pt = PT[sym]; m = sma(b['c'], n); tr = []; pos = None
    for i in range(1, len(b['t']) - 1):
        t = int(b['t'][i]); nyt = ny_local(t); mm = nyt.hour * 60 + nyt.minute; nxt = i + 1
        closing = (mm >= 16 * 60 + 30 and mm < 18 * 60) or (nyt.weekday() == 4 and mm >= 16 * 60 + 30) or nyt.weekday() == 5
        if pos and (closing or np.sign(b['c'][i] - m[i]) != pos[0]):
            d, op, ent = pos; ex = b['o'][nxt] + (b['s'][nxt] * pt if d < 0 else 0); g = (ex - ent) * d - 2 * COM[sym]
            tr.append((op, int(b['t'][nxt]), g / (0.01 * ent))); pos = None
        if pos is None and not closing and not np.isnan(m[i]) and (mm >= 18 * 60 + 15 or mm < 16 * 60 + 30) and not (nyt.weekday() == 6 and mm < 18 * 60 + 15):
            d = 1 if b['c'][i] > m[i] else -1; ent = b['o'][nxt] + (b['s'][nxt] * pt if d > 0 else 0); pos = (d, int(b['t'][nxt]), ent)
    return result(tr, f'R1 gold M15 SMA{n} flip, flat 16:45 NY')


def r2():
    sym = 'US500'; r = np.fromfile(F / f'{sym}_m1.bin', dtype=DT); pt = PT[sym]; daily = {}
    for t, c, s, o in zip(r['t'], r['c'], r['s'], r['o']):
        nyt = ny_local(int(t)); key = nyt.date()
        if nyt.hour * 60 + nyt.minute <= 15 * 60 + 59: daily[key] = (int(t), c, s)
    ds = sorted(daily); C = np.array([daily[d][1] for d in ds]); m = sma(C, 200); tr = []; pos = None
    for i in range(200, len(ds)):
        t, c, s = daily[ds[i]]
        if pos is None and c > m[i] and c <= C[i - 6:i + 1].min(): pos = (t, c + s * pt)
        elif pos and c >= C[i - 6:i + 1].max(): tr.append((pos[0], t, (c - pos[1]) / (0.01 * pos[1]))); pos = None
    return result(tr, 'R2 S&P double sevens (daily, SMA200)')


def r3():
    sym = 'US100'; r = load(sym, 5); b = bars(r, 5); pt = PT[sym]; e9, e21 = ema(b['c'], 9), ema(b['c'], 21); tr = []; i = 25
    while i < len(b['t']) - 1:
        t = int(b['t'][i]); nyt = ny_local(t); mm = nyt.hour * 60 + nyt.minute
        if nyt.weekday() < 5 and 9 * 60 + 30 <= mm <= 15 * 60 + 30 and e9[i] > e21[i] and e9[i - 1] <= e21[i - 1]:
            sl = None
            for k in range(i - 2, max(i - 60, 2), -1):
                if b['l'][k] < min(b['l'][k - 2:k]) and b['l'][k] < min(b['l'][k + 1:k + 3]): sl = b['l'][k]; break
            ent = b['o'][i + 1] + b['s'][i + 1] * pt
            if sl and sl < ent:
                R = ent - sl; tp = ent + 1.5 * R; j = i + 1; ex = None
                while j < len(b['t']):
                    nj = ny_local(int(b['t'][j])); mj = nj.hour * 60 + nj.minute
                    if b['l'][j] <= sl: ex = sl; break
                    if b['h'][j] >= tp: ex = tp; break
                    if mj >= 15 * 60 + 55 or nj.date() != nyt.date(): ex = b['o'][j]; break
                    j += 1
                if ex is not None: tr.append((int(b['t'][i + 1]), int(b['t'][j]), (ex - ent) / R)); i = j
        i += 1
    return result(tr, 'R3 US100 M5 EMA9/21 cross long, swing-low stop, 1.5R (base rule)')


def r4():
    sym = 'XAUUSD'; r = load(sym, 2); b = bars(r, 60); pt = PT[sym]; pos = {int(t): i for i, t in enumerate(b['t'])}; tr = []
    d0 = START
    while d0 < int(b['t'][-1]):
        day = datetime.fromtimestamp(d0, UTC)
        if day.weekday() < 5:
            h8 = d0 + (8 - lonoff(d0 + 8 * 3600)) * 3600; i = pos.get(h8)
            if i is not None and i + 1 < len(b['t']) and int(b['t'][i + 1]) == h8 + 3600 and b['c'][i] != b['o'][i]:
                d = 1 if b['c'][i] > b['o'][i] else -1; sl = b['l'][i] if d > 0 else b['h'][i]
                ent = b['o'][i + 1] + (b['s'][i + 1] * pt if d > 0 else 0); R = (ent - sl) * d; end = h8 + 5 * 3600
                m1 = r[(r['t'] >= h8 + 3600) & (r['t'] < end)]; ex = None
                if R > 0:
                    for row in m1:
                        if (d > 0 and row['l'] <= sl) or (d < 0 and row['h'] + row['s'] * pt >= sl): ex = sl; break
                    if ex is None and len(m1): ex = m1['c'][-1] + (m1['s'][-1] * pt if d < 0 else 0)
                    if ex is not None: tr.append((h8 + 3600, end, ((ex - ent) * d - 2 * COM[sym]) / R))
        d0 += 86400
    return result(tr, 'R4 gold first London hour, stop other end, out 13:00 London')


if __name__ == '__main__':
    out = {}
    out['R4'] = r4(); out['R1 SMA50'] = r1(50); out['R1 SMA200'] = r1(200); out['R2'] = r2(); out['R3'] = r3()
    (H / 'REELS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
