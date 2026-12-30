"""Is FTMO USDJPY 2021 bad data? FTMO M1 bars used in the runs (CalyxFTMO2/USDJPY_m1.bin, clock-fixed) vs Dukascopy real-tick M1 bid bars
(USDJPY Gotobi PLB Raw 2026-12-08/data/USDJPY_m1.npy), per ISO week and per year 2020-2026: clock lag, close gap, bar-range ratio, bars whose high / low lie
> 3 pips outside the Dukascopy bar, spread. -> USDJPY2021_CHECK.json"""
import json, os
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc
src = (B / 'FTMO Out Of Sample 2018-2019 2026-12-27/clock_oos.py').read_text(encoding='utf-8'); ns = {'__file__': str(B / 'FTMO Out Of Sample 2018-2019 2026-12-27/clock_oos.py')}
exec(src.split('\nout = ')[0], ns)
DT = ns['DT']; C = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files'
f = np.fromfile(C / 'CalyxFTMO2/USDJPY_m1.bin', dtype=DT); u = np.load(B / 'USDJPY Gotobi PLB Raw 2026-12-08/data/USDJPY_m1.npy')
t0, t1 = datetime(2020, 1, 1, tzinfo=UTC).timestamp(), datetime(2026, 12, 5, tzinfo=UTC).timestamp()
f = f[(f['t'] >= t0) & (f['t'] < t1)]; u = u[(u[:, 0] >= t0) & (u[:, 0] < t1)]
dt = u[:, 0].astype(np.int64); lag = ns['lags'](f, dt, u[:, 4])
_, i, j = np.intersect1d(dt, f['t'], return_indices=True); du, ff = u[i], f[j]
gap = np.abs(ff['c'] - du[:, 4]); rr = np.where(du[:, 2] > du[:, 3], (ff['h'] - ff['l']) / np.maximum(du[:, 2] - du[:, 3], 1e-9), np.nan)
out_hi = ff['h'] > du[:, 2] + 0.03; out_lo = ff['l'] < du[:, 3] - 0.03; spike = out_hi | out_lo
wk = np.array([datetime.fromtimestamp(int(t), UTC).strftime('%G-W%V') for t in ff['t']]); yr = np.array([datetime.fromtimestamp(int(t), UTC).year for t in ff['t']])
weeks = {}
for w in sorted(set(wk.tolist())):
    m = wk == w
    weeks[w] = dict(lag=(lag.get(w) or [None])[0], corr=(lag.get(w) or [None, None])[1], bars=int(m.sum()), median_close_gap_pips=round(float(np.median(gap[m])) * 100, 2),
                    range_ratio=round(float(np.nanmedian(rr[m])), 2), bars_3pip_outside=int(spike[m].sum()), ftmo_spread_pts=int(np.median(ff['s'][m])))
years = {}
for y in range(2020, 2027):
    m = yr == y
    if not m.any(): continue
    years[y] = dict(matched_bars=int(m.sum()), ftmo_bars=int(((f['t'] >= datetime(y, 1, 1, tzinfo=UTC).timestamp()) & (f['t'] < datetime(y + 1, 1, 1, tzinfo=UTC).timestamp())).sum()),
                    duka_bars=int(((dt >= datetime(y, 1, 1, tzinfo=UTC).timestamp()) & (dt < datetime(y + 1, 1, 1, tzinfo=UTC).timestamp())).sum()),
                    median_close_gap_pips=round(float(np.median(gap[m])) * 100, 2), p99_close_gap_pips=round(float(np.percentile(gap[m], 99)) * 100, 1),
                    range_ratio=round(float(np.nanmedian(rr[m])), 2), bars_3pip_outside=int(spike[m].sum()), weeks_lag_not_0=sum(1 for w, v in weeks.items() if w.startswith(str(y)) and v['lag'] not in (0, None)),
                    ftmo_spread_pts=int(np.median(ff['s'][m])), ftmo_spread_p90=int(np.percentile(ff['s'][m], 90)))
flag = {w: v for w, v in weeks.items() if v['lag'] not in (0, None) or v['bars_3pip_outside'] > 20 or v['median_close_gap_pips'] > 1.0 or not (0.7 <= v['range_ratio'] <= 1.4)}
(H / 'USDJPY2021_CHECK.json').write_text(json.dumps(dict(years=years, flagged_weeks=flag, weeks=weeks), indent=1))
for y, v in years.items(): print(y, v)
print('flagged weeks', len(flag)); [print(' ', w, v) for w, v in list(flag.items())[:30]]
