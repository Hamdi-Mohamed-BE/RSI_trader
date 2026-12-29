"""Why does Gold Breakout lose -16R in 2021 on FTMO prices but make +12R on Exness? Per ISO week of 2021-2022: clock lag of the FTMO gold bars used in the runs
(CalyxFTMO2/XAUUSD_m1.bin, after fix_clock.py) vs Dukascopy UTC gold (make_bars.py tag 2021), price gap and bar-range ratio. -> GOLD2021_CHECK.json"""
import importlib.util, json, os
from pathlib import Path
from collections import defaultdict
from datetime import datetime, timezone
import numpy as np
H = Path(__file__).resolve().parent; UTC = timezone.utc
s = importlib.util.spec_from_file_location('ck', H.parent / 'FTMO Out Of Sample 2018-2019 2026-12-27/clock_oos.py')
src = (H.parent / 'FTMO Out Of Sample 2018-2019 2026-12-27/clock_oos.py').read_text(encoding='utf-8'); ns = {}
ns["__file__"] = str(H.parent / "FTMO Out Of Sample 2018-2019 2026-12-27/clock_oos.py"); exec(src.split('\nfor n in')[0].split('\nout = ')[0], ns)   # only imports, constants and lags()
DT = ns['DT']; C = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files'
f = np.fromfile(C / 'CalyxFTMO2/XAUUSD_m1.bin', dtype=DT); d = np.fromfile(C / 'CalyxOOS/XAUUSD_duka2021_m1.bin', dtype=DT)
t0, t1 = datetime(2021, 1, 1, tzinfo=UTC).timestamp(), datetime(2022, 1, 8, tzinfo=UTC).timestamp()
f = f[(f['t'] >= t0) & (f['t'] < t1)]; d = d[(d['t'] >= t0) & (d['t'] < t1)]
lag = ns['lags'](f, d['t'], d['c'])
fm = dict(zip(f['t'].tolist(), range(len(f)))); gap = defaultdict(list); rng = defaultdict(list); sp = defaultdict(list)
for i, t in enumerate(d['t'].tolist()):
    j = fm.get(t)
    if j is None: continue
    w = datetime.fromtimestamp(t, UTC).strftime('%G-W%V'); gap[w].append(abs(f['c'][j] - d['c'][i])); r = d['h'][i] - d['l'][i]
    if r > 0: rng[w].append((f['h'][j] - f['l'][j]) / r)
    sp[w].append(f['s'][j])
out = {}
for w in sorted(set(lag) | set(gap)):
    out[w] = dict(lag=(lag.get(w) or [None])[0], corr=(lag.get(w) or [None, None])[1], median_abs_close_gap=round(float(np.median(gap[w])), 3) if gap[w] else None,
                  range_ratio=round(float(np.median(rng[w])), 2) if rng[w] else None, ftmo_bars=len(gap[w]), ftmo_median_spread_pts=int(np.median(sp[w])) if sp[w] else None)
bad = {w: v for w, v in out.items() if v['lag'] not in (0, None) or (v['median_abs_close_gap'] or 0) > 1.0 or (v['range_ratio'] or 1) < 0.7 or (v['range_ratio'] or 1) > 1.4}
(H / 'GOLD2021_CHECK.json').write_text(json.dumps(dict(weeks=out, flagged=bad), indent=1))
print('weeks', len(out), 'flagged', len(bad))
for w, v in list(bad.items())[:40]: print(w, v)
mg = [v['median_abs_close_gap'] for v in out.values() if v['median_abs_close_gap'] is not None]; print('median weekly close gap', np.median(mg), 'range ratio median', np.median([v['range_ratio'] for v in out.values() if v['range_ratio']]))
for q in ('2021', '2022'): print(q, 'spread', np.median([v['ftmo_median_spread_pts'] for w, v in out.items() if w.startswith(q) and v['ftmo_median_spread_pts']]))
