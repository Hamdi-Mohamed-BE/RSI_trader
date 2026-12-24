"""Rebuild NOTWIDE / W10 / W15 from the valid ALL run (Dec 21) because the Dec 22 runs lost every Friday (broker holiday session table pulled
into the tester at ~21:57 local; 'Market closed' at 10:01 NY on all Fridays). Same EA, same 10:01 -> 12:00 trade on every weekday in ALL; a variant
= ALL trades on the days its filter selects. Day ratio rebuilt from the read-only M1 export and checked against the valid Mon-Thu days of the Dec 22 runs."""
import gzip, json, statistics, collections, datetime
import numpy as np
from pathlib import Path
H = Path(__file__).resolve().parent
def T(k): return {t['open_time'][:10]: t for t in json.loads(gzip.open(H / f'native/nw-USTEC-{k}-all/trades.json.gz').read())}
A, M = T('E13_ALL'), T('E13_MAIN'); W10d, W15d, NWd = T('E13_W10'), T('E13_W15'), T('E13_NOTWIDE')
x = np.load(H.parent / 'Best 1-Step Since 2019 2026-12-15/bars/USTEC_m1.npy'); t = x[:, 0].astype(np.int64)
def off(ts):
    d = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc); y = d.year
    def ns(m, n): f = datetime.date(y, m, 1); return 1 + (6 - f.weekday()) % 7 + (n - 1) * 7
    a = datetime.datetime(y, 3, ns(3, 2), 7, tzinfo=datetime.timezone.utc).timestamp(); b = datetime.datetime(y, 11, ns(11, 1), 6, tzinfo=datetime.timezone.utc).timestamp()
    return -4 if a <= ts < b else -5
ny = t + np.array([off(int(v)) for v in t]) * 3600; mn = (ny % 86400) // 60; dd = ny // 86400
cash = (mn >= 570) & (mn < 960)
rng = {}
for d in np.unique(dd[cash]):
    m = cash & (dd == d); rng[int(d)] = float(x[m, 2].max() - x[m, 3].min())
days = sorted(rng); ratio = {}
for i in range(21, len(days)):
    y = days[i - 1]; med = statistics.median(rng[z] for z in days[i - 21:i - 1]); ratio[days[i]] = rng[y] / med
def dkey(s): return int(datetime.date.fromisoformat(s).toordinal() - datetime.date(1970, 1, 1).toordinal())
chk = collections.Counter()
for k, thr, dd_ in (('MAIN', 1.2, M), ('W10', 1.0, W10d), ('W15', 1.5, W15d)):
    for d in A:
        if datetime.date.fromisoformat(d).weekday() == 4 and k != 'MAIN': continue
        r = ratio.get(dkey(d)); pred = r is not None and r > thr; chk[(k, pred == (d in dd_))] += 1
print('agreement (variant, match): count', dict(chk))
out = {}
for k, thr in (('E13_W10', 1.0), ('E13_W15', 1.5)):
    out[k] = [A[d] for d in A if ratio.get(dkey(d), 0) > thr]
out['E13_NOTWIDE'] = [A[d] for d in A if d not in M]
json.dump({k: [dict(open_time=t_['open_time'], net=t_['net_profit'], open=t_['open_price'], close=t_['close_price']) for t_ in v] for k, v in out.items()}, open(H / 'DERIVED.json', 'w'))
for k, v in out.items():
    print(k, len(v), 'fridays', sum(datetime.date.fromisoformat(t_['open_time'][:10]).weekday() == 4 for t_ in v))
