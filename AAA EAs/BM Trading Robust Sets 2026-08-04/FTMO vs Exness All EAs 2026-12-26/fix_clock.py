"""Clock fix (2026-12-26): clock_weeks.py found FTMO-Server2 followed the EU DST dates until early 2021 -> in the weeks between the US and EU switches the export (US rule) is 60 min off
(FTMO bar at t matches Exness at t + 60 min). Shift those bars by +3600 s, per symbol, using the detected weeks (BTCUSD: the weeks common to XAUUSD and USDJPY; no Exness BTC M1 to check).
Writes <NAME>_m1.bin in place once (originals kept as <NAME>_m1.uscl.bin)."""
import json, os, shutil
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; F = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2'
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
W = json.loads((H / 'CLOCK_WEEKS.json').read_text())
weeks = {n: {k for k, v in W[n]['lag_not_zero'].items() if v[0] == -60} for n in W}
weeks['BTCUSD'] = weeks['XAUUSD'] & weeks['USDJPY']; out = {}
for n, ws in weeks.items():
    p = F / f'{n}_m1.bin'; o = F / f'{n}_m1.uscl.bin'
    if not o.exists(): shutil.copy2(p, o)
    a = np.fromfile(o, dtype=DT); wk = np.array([datetime.fromtimestamp(int(t), timezone.utc).strftime('%G-W%V') for t in a['t']])
    m = np.isin(wk, sorted(ws)); a['t'][m] += 3600; a = np.sort(a, order='t'); k = np.ones(len(a), bool); k[1:] = a['t'][1:] != a['t'][:-1]; a = a[k]
    a.tofile(p); out[n] = dict(weeks=sorted(ws), bars_shifted=int(m.sum()), dupes_dropped=int((~k).sum())); print(n, out[n], flush=True)
(H / 'CLOCK_FIX.json').write_text(json.dumps(out, indent=1))
