"""(clock_1720.py = 2016-11 -> 2021-01 version for export_1720.py; gold weeks before the Dukascopy gold data (2017-10) take the USDJPY weeks = same server clock.)
Clock check + fix of the FTMO 2017-2020 export (export_oos.py) against Dukascopy UTC prices: per ISO week, the lag (-120/-60/0/+60/+120 min) that best aligns FTMO M1 close
changes with Dukascopy M1 close changes. USDJPY reference = Gotobi store bars (USDJPY Gotobi PLB Raw 2026-12-08/data/USDJPY_m1.npy); XAUUSD reference = Dukascopy XAU ticks
(make_bars.py -> CalyxOOS/XAUUSD_duka_m1.bin); BTCUSD = weeks found for BOTH XAUUSD and USDJPY (no Dukascopy BTC). Weeks with lag -60 get +3600 s (as FTMO vs Exness fix_clock.py).
Then XAUUSD spread x10 (FTMO 2 digits vs clone 3 digits, as fix_spread.py). -> CalyxOOS/<NAME>_ftmo_m1.bin, CLOCK_OOS.json"""
import json, os
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; F = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxOOS'
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]


def lags(f, ref_t, ref_c):
    fm = dict(zip((f['t'] // 60).tolist(), f['c'].tolist())); em = dict(zip((ref_t // 60).tolist(), ref_c.tolist())); weeks = defaultdict(list)
    for m in em: weeks[datetime.fromtimestamp(m * 60, timezone.utc).strftime('%G-W%V')].append(m)
    res = {}
    for wk, ms in sorted(weeks.items()):
        best = None
        for lag in (-120, -60, 0, 60, 120):
            x, y = [], []
            for m in ms:
                a0, a1, b0, b1 = em.get(m - 1), em.get(m), fm.get(m + lag - 1), fm.get(m + lag)
                if None not in (a0, a1, b0, b1): x.append(a1 - a0); y.append(b1 - b0)
            if len(x) > 300:
                c = float(np.corrcoef(x, y)[0, 1])
                if best is None or c > best[1]: best = (lag, round(c, 3))
        res[wk] = best
    return res


out = {}; T0 = datetime(2016, 11, 1, tzinfo=timezone.utc).timestamp(); T1 = datetime(2021, 1, 10, tzinfo=timezone.utc).timestamp()
u = np.load(B / 'USDJPY Gotobi PLB Raw 2026-12-08/data/USDJPY_m1.npy', mmap_mode='r'); ut = u[:, 0].astype(np.int64); k = (ut >= T0) & (ut < T1)
x = np.fromfile(F / 'XAUUSD_duka1720_m1.bin', dtype=DT)
ref = {'USDJPY': (ut[k], np.asarray(u[k, 4])), 'XAUUSD': (x['t'], x['c'])}
for n in ('USDJPY', 'XAUUSD'):
    f = np.fromfile(F / f'{n}_ftmo1720_m1.uscl.bin', dtype=DT); r = lags(f, *ref[n])
    out[n] = dict(weeks=len(r), lag_counts={str(l): sum(1 for v in r.values() if v and v[0] == l) for l in (-120, -60, 0, 60, 120)}, not_zero={w: v for w, v in r.items() if v and v[0] != 0},
                  no_check=[w for w, v in r.items() if not v])
    print(n, out[n]['lag_counts'], 'unchecked', len(out[n]['no_check']), flush=True)
fix = {n: {w for w, v in out[n]['not_zero'].items() if v[0] == -60} for n in ('USDJPY', 'XAUUSD')}
pre = {w for w in fix['USDJPY'] if w < '2017-W40'}; fix['XAUUSD'] |= pre; fix['BTCUSD'] = (fix['USDJPY'] & fix['XAUUSD']) | pre; out['gold_weeks_from_usdjpy'] = sorted(pre)
odd = {n: {w: v for w, v in out[n]['not_zero'].items() if v[0] != -60} for n in ('USDJPY', 'XAUUSD')}; out['odd_lags'] = odd
for n, ws in fix.items():
    a = np.fromfile(F / f'{n}_ftmo1720_m1.uscl.bin', dtype=DT); wk = np.array([datetime.fromtimestamp(int(t), timezone.utc).strftime('%G-W%V') for t in a['t']])
    m = np.isin(wk, sorted(ws)); a['t'][m] += 3600; a = np.sort(a, order='t'); kk = np.ones(len(a), bool); kk[1:] = a['t'][1:] != a['t'][:-1]; a = a[kk]
    if n == 'XAUUSD': a['s'] = a['s'] * 10
    a.tofile(F / f'{n}_ftmo1720_m1.bin'); out[f'fix {n}'] = dict(weeks=sorted(ws), bars_shifted=int(m.sum()), dupes_dropped=int((~kk).sum())); print('fix', n, len(ws), 'weeks', int(m.sum()), 'bars', flush=True)
# re-check after the fix
for n in ('USDJPY', 'XAUUSD'):
    r = lags(np.fromfile(F / f'{n}_ftmo1720_m1.bin', dtype=DT), *ref[n]); out[f'after {n}'] = {w: v for w, v in r.items() if v and v[0] != 0}; print('after', n, out[f'after {n}'] or 'all 0', flush=True)
(H / 'CLOCK_1720.json').write_text(json.dumps(out, indent=1))
