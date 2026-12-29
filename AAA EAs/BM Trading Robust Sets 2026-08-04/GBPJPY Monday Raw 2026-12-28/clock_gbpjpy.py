"""Clock check of the FTMO GBPJPY export vs Exness GBPJPY M1 (UTC; Reels Robustness 2026-12-24/bars) per ISO week, lags() of FTMO Out Of Sample/clock_oos.py.
Weeks at -60 min get +3600 s (FTMO server used EU DST dates before 2021). -> CalyxFTMO2/GBPJPY_m1.bin, CLOCK.json"""
import json, os
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; src = (H.parent / 'FTMO Out Of Sample 2018-2019 2026-12-27/clock_oos.py').read_text(encoding='utf-8')
ns = {'__file__': str(H.parent / 'FTMO Out Of Sample 2018-2019 2026-12-27/clock_oos.py')}; exec(src.split('\nfor n in')[0].split('\nout = ')[0], ns)
DT = ns['DT']; F = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2'
e = np.load(H.parent / 'Reels Robustness 2026-12-24/bars/GBPJPY_m1.npy'); f = np.fromfile(F / 'GBPJPY_m1.uscl.bin', dtype=DT)
lag = ns['lags'](f, e[:, 0].astype(np.int64), e[:, 4]); bad = {w: v for w, v in lag.items() if v and v[0] != 0}
cnt = {str(l): sum(1 for v in lag.values() if v and v[0] == l) for l in (-120, -60, 0, 60, 120)}; print('lags', cnt, 'not zero', bad)
from datetime import datetime, timezone
wk = np.array([datetime.fromtimestamp(t, timezone.utc).strftime('%G-W%V') for t in f['t']]); fix = {w for w, v in bad.items() if v[0] == -60}
m = np.isin(wk, list(fix)); f['t'][m] += 3600; o = np.argsort(f['t'], kind='stable'); f = f[o]; k = np.ones(len(f), bool); k[1:] = f['t'][1:] != f['t'][:-1]; f = f[k]
f.tofile(F / 'GBPJPY_m1.bin'); after = {w: v for w, v in ns['lags'](f, e[:, 0].astype(np.int64), e[:, 4]).items() if v and v[0] != 0}
(H / 'CLOCK.json').write_text(json.dumps(dict(lag_counts=cnt, fixed_weeks=sorted(fix), other=dict((w, v) for w, v in bad.items() if v[0] != -60), after=after), indent=1)); print('fixed', sorted(fix), 'after', after or 'all 0')
