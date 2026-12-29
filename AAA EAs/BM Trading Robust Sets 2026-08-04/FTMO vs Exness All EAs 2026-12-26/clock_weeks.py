"""Weekly version (clock_weeks.py). Clock check of the CalyxFTMO2 export: per calendar month, the lag (minutes, -120..+120) that best aligns FTMO M1 close changes with Exness (UTC) M1 close changes. Expect 0 everywhere."""
import json, os, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; F = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2'
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
out = {}
for n, ex in (('XAUUSD', 'XAUUSD'), ('US100', 'USTEC'), ('USDJPY', 'USDJPY')):
    f = np.fromfile(F / f'{n}_m1.bin', dtype=DT); e = np.load(B / f'Best 1-Step Since 2019 2026-12-15/bars/{ex}_m1.npy')
    fm = {int(t) // 60: c for t, c in zip(f['t'], f['c'])}; em = {int(t) // 60: c for t, c in zip(e[:, 0], e[:, 4])}
    months = defaultdict(list)
    for m in em: months[datetime.fromtimestamp(m * 60, timezone.utc).strftime('%G-W%V')].append(m)
    res = {}
    for mo, ms in sorted(months.items()):
        ms = sorted(ms); best = None
        for lag in range(-120, 121, 60):
            x = []; y = []
            for m in ms:
                a0, a1, b0, b1 = em.get(m - 1), em.get(m), fm.get(m + lag - 1), fm.get(m + lag)
                if None not in (a0, a1, b0, b1): x.append(a1 - a0); y.append(b1 - b0)
            if len(x) > 300:
                c = float(np.corrcoef(x, y)[0, 1])
                if best is None or c > best[1]: best = (lag, c)
        res[mo] = best
    bad = {k: v for k, v in res.items() if v and v[0] != 0}
    out[n] = dict(months=len(res), lag_not_zero=bad); print(n, 'months', len(res), 'lag != 0:', bad or 'none', flush=True)
(H / 'CLOCK_WEEKS_AFTER.json').write_text(json.dumps(out, indent=1))
