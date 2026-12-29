"""US100 2020 -> today stitched M1 bars (owner 2026-12-28: raw tests from 2020 start till today; FTMO prices are the source of truth where they exist).
Dukascopy US100 bars (make_bars.py tag 2020hy, UTC) before STITCH, FTMO US100 bars (CalyxFTMO2/US100_m1.bin, UTC after fix_clock) from STITCH (first full FTMO week).
Checks: overlap week close gap / spread. The Dukascopy part is shifted by the median FTMO - Dukascopy close gap of the overlap week (constant, so the stitch has no price jump). -> Common\\Files\\CalyxOOS\\US100_hyb2020_m1.bin, STITCH.json"""
import json, os
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]; UTC = timezone.utc
C = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files'; H = Path(__file__).resolve().parent
STITCH = datetime(2021, 9, 20, tzinfo=UTC).timestamp()
d = np.fromfile(C / 'CalyxOOS/US100_duka2020hy_m1.bin', dtype=DT); f = np.fromfile(C / 'CalyxFTMO2/US100_m1.bin', dtype=DT)
w0, w1 = datetime(2021, 9, 13, tzinfo=UTC).timestamp(), STITCH
_, i, j = np.intersect1d(d['t'][(d['t'] >= w0) & (d['t'] < w1)], f['t'][(f['t'] >= w0) & (f['t'] < w1)], return_indices=True)
dd = d[(d['t'] >= w0) & (d['t'] < w1)][i]; ff = f[(f['t'] >= w0) & (f['t'] < w1)][j]
info = dict(stitch_utc='2021-09-20T00:00Z', overlap_bars=int(len(i)), median_close_gap=round(float(np.median(ff['c'] - dd['c'])), 2), median_abs_gap=round(float(np.median(np.abs(ff['c'] - dd['c']))), 2),
            duka_median_spread_pts=int(np.median(dd['s'])), ftmo_median_spread_pts=int(np.median(ff['s'])))
dp = d[(d['t'] >= datetime(2019, 12, 1, tzinfo=UTC).timestamp()) & (d['t'] < STITCH)].copy(); g = info['median_close_gap']
for k in ('o', 'h', 'l', 'c'): dp[k] = np.round(dp[k] + g, 2)
out = np.concatenate([dp, f[f['t'] >= STITCH]]); info['duka_shift_points'] = g
assert np.all(np.diff(out['t']) > 0); out['v'] = np.maximum(out['v'], 20)
out.tofile(C / 'CalyxOOS/US100_hyb2020_m1.bin'); info.update(bars=int(len(out)), first=str(datetime.fromtimestamp(out['t'][0], UTC)), last=str(datetime.fromtimestamp(out['t'][-1], UTC)))
(H / 'STITCH.json').write_text(json.dumps(info, indent=1)); print(info)
