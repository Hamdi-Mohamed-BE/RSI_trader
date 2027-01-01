"""BTC Day Trade Search step 3 (owner 2026-12-31: "run different ideas, one by one"). Raw MAIN runs, rules fixed before running, no tuning.
FTMO BTC M1 bars (CalyxFTMO2/BTCUSD_m1.bin, UTC, bid; ask = bid + bar spread), 2020-01-01 -> data end, weekdays only, flat before Saturday.
Fills: stop orders at the level (or the bar open if it gaps through); market orders at the bar open; buys pay the spread at entry, shorts at exit / stop (ask).
Stop and target checked on every M1 bar, stop first if both in one bar. FTMO commission 0.032% of notional per side. R = initial stop distance.
python ideas.py <name>   -> IDEAS.json (one entry per idea)"""
import json, os, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; UTC = timezone.utc; COM = 0.00032
r = np.fromfile(Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2/BTCUSD_m1.bin',
                dtype=[('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')])
r = r[r['t'] >= int(datetime(2019, 11, 1, tzinfo=UTC).timestamp())]
T, O, Hh, L, C, V, S = r['t'], r['o'], r['h'], r['l'], r['c'], r['v'], r['s'] * 0.01
D0 = int(datetime(2020, 1, 1, tzinfo=UTC).timestamp()); END = datetime.fromtimestamp(int(T[-1]), UTC).strftime('%Y-%m-%d')
DAY = T // 86400


def at(t): return int(np.searchsorted(T, t))


def run(side, entry_t, last_entry_t, exit_t, level=None, stop=None, stop_dist=None, target_R=None):
    """side +1/-1; level=None -> market at entry_t; else stop order waiting entry_t..last_entry_t. stop = price or stop_dist from fill."""
    i = at(entry_t); j_end = at(exit_t)
    if i >= len(T) or T[i] >= exit_t: return None
    if level is None: fill = O[i] + (S[i] if side > 0 else 0)
    else:
        k = i
        while k < len(T) and T[k] < last_entry_t:
            trig = (Hh[k] + S[k] >= level) if side > 0 else (L[k] <= level)
            if trig:
                fill = max(level, O[k] + S[k]) if side > 0 else min(level, O[k]); i = k; break
            k += 1
        else: return None
    sl = stop if stop is not None else fill - side * stop_dist
    R = (fill - sl) * side
    if R <= 0: return None
    tp = fill + side * target_R * R if target_R else None
    for k in range(i, min(j_end, len(T))):
        first = (k == i and level is not None)
        hi, lo = (Hh[k] + S[k], L[k] + S[k]) if side < 0 else (Hh[k], L[k])   # shorts exit on the ask
        if (side > 0 and lo <= sl) or (side < 0 and hi >= sl): ex = sl; break
        if tp and not first and ((side > 0 and hi >= tp) or (side < 0 and lo <= tp)): ex = tp; break
    else:
        k = min(j_end, len(T) - 1); ex = O[k] + (S[k] if side < 0 else 0)
    spr = (S[i] if side > 0 else (S[k] if ex != sl and ex != tp else 0)) / R    # spread paid, in R (stop / target fills already include it)
    return (int(T[i]), int(T[k]), ((ex - fill) * side - COM * (fill + ex)) / R, COM * (fill + ex) / R, side, R, (tp - fill) * side if tp else None, spr)


def weekdays():
    for d in range(D0 // 86400, int(T[-1]) // 86400):
        if datetime.fromtimestamp(d * 86400, UTC).weekday() < 5: yield d * 86400


def rng(a, b):
    i, j = at(a), at(b)
    return (float(Hh[i:j].max()), float(L[i:j].min())) if j > i else None


# ---------------------------------------------------------------- ideas
def asia_break():   # A: 00:00-08:00 UTC range; stop orders both sides 08:00-16:00, stop = other side, 2R, out 20:00 UTC; first fill only (the other side cancelled)
    out = []
    for d in weekdays():
        g = rng(d, d + 8 * 3600)
        if not g: continue
        hi, lo = g
        a = run(1, d + 8 * 3600, d + 16 * 3600, d + 20 * 3600, level=hi, stop=lo, target_R=2)
        b = run(-1, d + 8 * 3600, d + 16 * 3600, d + 20 * 3600, level=lo, stop=hi, target_R=2)
        x = min([q for q in (a, b) if q], key=lambda q: q[0], default=None)
        if x: out.append(x)
    return out


def nyoff(d):   # New York UTC offset (hours) for the day starting at UTC epoch d
    y = datetime.fromtimestamp(d, UTC).year
    def nth(m, n):
        x = datetime(y, m, 1, tzinfo=UTC); x = x.timestamp() + ((6 - x.weekday()) % 7 + 7 * (n - 1)) * 86400; return x
    return 4 if nth(3, 2) + 7 * 3600 <= d + 12 * 3600 < nth(11, 1) + 6 * 3600 else 5


def ny(d, hh, mm=0): return d + (hh + nyoff(d)) * 3600 + mm * 60


def ny_orb():   # B: 09:30-10:30 NY range; stop orders both sides 10:30-14:00 NY, stop = other side, 2R, out 15:55 NY; first fill only
    out = []
    for d in weekdays():
        g = rng(ny(d, 9, 30), ny(d, 10, 30))
        if not g: continue
        hi, lo = g
        a = run(1, ny(d, 10, 30), ny(d, 14), ny(d, 15, 55), level=hi, stop=lo, target_R=2)
        b = run(-1, ny(d, 10, 30), ny(d, 14), ny(d, 15, 55), level=lo, stop=hi, target_R=2)
        x = min([q for q in (a, b) if q], key=lambda q: q[0], default=None)
        if x: out.append(x)
    return out


def pdhl():   # C: yesterday's UTC high / low breakout: stop orders 00:00-20:00 UTC, stop = yesterday's midpoint, no target, out 23:00 UTC; first fill only
    out = []
    for d in weekdays():
        g = rng(d - 86400, d)
        if not g: continue
        hi, lo = g; mid = (hi + lo) / 2
        a = run(1, d, d + 20 * 3600, d + 23 * 3600, level=hi, stop=mid)
        b = run(-1, d, d + 20 * 3600, d + 23 * 3600, level=lo, stop=mid)
        x = min([q for q in (a, b) if q], key=lambda q: q[0], default=None)
        if x: out.append(x)
    return out


IDEAS = {'A asia range breakout': asia_break, 'B new york open range breakout': ny_orb, 'C prior-day high/low breakout': pdhl}
W = dict(dev=('2020-01-01', '2023-12-27'), val=('2023-12-27', '2024-12-27'), oos=('2024-12-27', END), all=('2020-01-01', END))
ep = lambda d: datetime.fromisoformat(d).replace(tzinfo=UTC).timestamp()  # noqa: E731


def stats(x, a, b):
    x = [q for q in x if ep(a) <= q[0] < ep(b)]
    if not x: return dict(trades=0)
    v = np.array([q[2] for q in x]); eq = np.cumsum(v); mo = (ep(b) - ep(a)) / 86400 / 30.4375
    return dict(trades=len(x), per_month=round(len(x) / mo, 1), per_day=round(len(x) / mo / 21.74, 2), R=round(float(v.sum()), 1),
                PF=round(float(v[v > 0].sum() / -v[v < 0].sum()), 2), win=round(100 * float((v > 0).mean()), 1),
                dd=round(float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()), 1), commission_R=round(float(sum(q[3] for q in x)), 1))


if __name__ == '__main__':
    P = H / 'IDEAS.json'; OUT = json.loads(P.read_text()) if P.exists() else {}
    for nm in [k for k in IDEAS if k.startswith(sys.argv[1])]:
        x = IDEAS[nm](); w = {k: stats(x, *v) for k, v in W.items()}
        OUT[nm] = dict(windows=w, years={str(y): stats(x, f'{y}-01-01', f'{y + 1}-01-01').get('R') for y in range(2020, 2027)})
        print(nm, w['all'], '| dev/val/oos R', w['dev'].get('R'), w['val'].get('R'), w['oos'].get('R'), '| years', OUT[nm]['years'], flush=True)
    P.write_text(json.dumps(OUT, indent=1), encoding='utf-8')
