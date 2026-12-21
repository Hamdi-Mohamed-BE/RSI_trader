"""Stream of the 12 native runs (native/<key>) with the same transform as Best 1-Step 13 Since 2019 2026-12-15/build.py (weekend / holiday flat, 5-minute marks
from the read-only M1 export in bars/). Window 2026-11-01 -> 2026-12-19 00:00 UTC. -> INPUTS-WEEK.json"""
import importlib.util, json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; S13 = H.parent / 'Best 1-Step 13 Since 2019 2026-12-15'
spec = importlib.util.spec_from_file_location('b13', S13 / 'build.py'); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
B.H = H; B.T0 = datetime(2026, 11, 1, tzinfo=timezone.utc).timestamp(); B.T1 = datetime(2026, 12, 19, tzinfo=timezone.utc).timestamp()


def bars():
    out = {}
    for s in ('XAUUSD', 'USTEC', 'USDJPY'):
        m = np.load(H / 'bars' / f'{s}_m1.npy'); out[s] = (m[:, 0].astype(np.int64), m[:, 4])
    return out


B.bars = bars
W = B.load('wf', B.B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = bars(); allc = []
for key in B.NAME:
    if not (H / 'native' / key / 'trades.json.gz').exists(): continue
    cs, st, med = B.lane(key, W, BR); allc += cs; print(f'{key:38s} {len(cs):3d} {st}')
allc.sort(key=lambda c: (c['op'], c['ea']))
(H / 'INPUTS-WEEK.json').write_text(json.dumps(dict(year_begin_epoch=B.T0, year_end_exclusive_epoch=B.T1, window=['2026-11-01', '2026-12-19'],
                                                    _note='Best 1-Step BEST1STEP-20261215-12EA, native 2026-11-01 -> 12-18 (Best 1-Step Last Week 2026-12-20)', candidates=allc),
                                               separators=(',', ':')), encoding='utf-8'); print('stream', len(allc))
