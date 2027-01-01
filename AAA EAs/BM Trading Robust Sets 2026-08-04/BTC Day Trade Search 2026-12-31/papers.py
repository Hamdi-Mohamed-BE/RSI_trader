"""BTC Day Trade Search step 2 (owner 2026-12-31: "find ideas and papers online, ideally recent"). Rules taken as published, no tuning; FTMO BTC M1 bars
(Common\\Files\\CalyxFTMO2\\BTCUSD_m1.bin, UTC, bid + spread), 2020-01-01 -> data end, FTMO costs: spread from the bar + 0.032% of notional per side. 1x notional, no stop
(as published); R = 1% of price so results compare with the stop-based EAs only roughly. Weekdays only (FTMO funded: no holding over > 2 h breaks; FTMO BTC has
Saturday breaks).
  Q1 Quantpedia "The Seasonality of Bitcoin" (2023): long 21:00 -> 23:00 UTC every day.
  S1 Shen, Urquhart & Wang, Financial Review 2022 "Bitcoin intraday time-series momentum": first half-hour return predicts the last half-hour -> sign of 00:00-00:30 UTC,
     trade 23:30 -> 24:00 UTC same day in that direction.
  W1 Wu & Pinsky, JRFM 2026 19(9) 692: BTC 12 h sessions 08-20 / 20-08 UTC, Reversal / Reversal (position = minus the sign of the same session's previous return).
-> PAPERS.json"""
import json, os
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; UTC = timezone.utc
r = np.fromfile(Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2/BTCUSD_m1.bin',
                dtype=[('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')])
r = r[r['t'] >= int(datetime(2020, 1, 1, tzinfo=UTC).timestamp())]
T = r['t']; O = r['o']; S = r['s'] * 0.01; COM = 0.00032
idx = {int(t): i for i, t in enumerate(T)}
END = datetime.fromtimestamp(int(T[-1]), UTC).strftime('%Y-%m-%d')


def px(t, side):   # first bar at or after t (within 30 min): open bid; buy pays the spread
    for k in range(31):
        i = idx.get(t + 60 * k)
        if i is not None: return O[i] + (S[i] if side > 0 else 0.0)
    return None


def trade(t0, t1, side):
    a, b = px(t0, side), px(t1, -side)
    if a is None or b is None: return None
    g = (b - a) * side; c = COM * (a + b)
    return (t0, t1, (g - c) / (0.01 * a), c / (0.01 * a))


def days():
    d0 = datetime(2020, 1, 1, tzinfo=UTC).timestamp()
    for k in range(int((T[-1] - d0) // 86400)):
        t = int(d0 + k * 86400)
        if datetime.fromtimestamp(t, UTC).weekday() < 5: yield t


def q1(): return [x for t in days() if (x := trade(t + 21 * 3600, t + 23 * 3600, 1))]


def s1():
    out = []
    for t in days():
        a, b = px(t, -1), px(t + 1800, -1)
        if a is None or b is None or a == b: continue
        x = trade(t + 23 * 3600 + 1800, t + 86400 - 60, 1 if b > a else -1)
        if x: out.append(x)
    return out


def w1():
    out = []; prev = {}
    for t in days():
        for nm, s0 in (('day', t + 8 * 3600), ('night', t + 20 * 3600)):
            a, b = px(s0, -1), px(s0 + 12 * 3600, -1)
            if a is None or b is None: continue
            if nm in prev and prev[nm] != 0:
                nt = datetime.fromtimestamp(s0 + 12 * 3600, UTC).weekday()
                if nt < 5:   # never hold into Saturday
                    x = trade(s0, s0 + 12 * 3600, -prev[nm])
                    if x: out.append(x)
            prev[nm] = np.sign(b - a)
    return out


W = dict(dev=('2020-01-01', '2023-12-27'), val=('2023-12-27', '2024-12-27'), oos=('2024-12-27', END), all=('2020-01-01', END))
ep = lambda d: datetime.fromisoformat(d).replace(tzinfo=UTC).timestamp()  # noqa: E731


def stats(x, a, b):
    x = [q for q in x if ep(a) <= q[0] < ep(b)]
    if not x: return dict(trades=0)
    v = np.array([q[2] for q in x]); eq = np.cumsum(v); mo = (ep(b) - ep(a)) / 86400 / 30.4375
    return dict(trades=len(x), per_month=round(len(x) / mo, 1), R=round(float(v.sum()), 1), PF=round(float(v[v > 0].sum() / -v[v < 0].sum()), 2), win=round(100 * float((v > 0).mean()), 1),
                dd=round(float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()), 1), avg_R=round(float(v.mean()), 4), commission_R=round(float(sum(q[3] for q in x)), 1))


out = {}
for nm, f in (('Q1 Quantpedia 21-23 UTC long', q1), ('S1 Shen first-half-hour -> last half-hour', s1), ('W1 Wu-Pinsky 12h reversal', w1)):
    x = f(); out[nm] = dict(windows={w: stats(x, *v) for w, v in W.items()},
                            years={str(y): stats(x, f'{y}-01-01', f'{y + 1}-01-01').get('R') for y in range(2020, 2027)})
    print(nm, {w: (out[nm]['windows'][w].get('trades'), out[nm]['windows'][w].get('R'), out[nm]['windows'][w].get('PF')) for w in W}, 'years', out[nm]['years'], flush=True)
(H / 'PAPERS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
