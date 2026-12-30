"""Stream of the 14 Steady native runs (native/<key>, run.py) with the Best 1-Step 13 Since 2019 build.py transform (FIFO positions from the report, 1R = entry order S/L,
weekend / holiday flat, 5-minute marks from the read-only Exness M1 export in bars/). Window 2026-12-01 -> 2026-12-31 UTC. -> INPUTS-WEEKS.json, LANES.json"""
import importlib.util, json, statistics
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; S13 = H.parent / 'Best 1-Step 13 Since 2019 2026-12-15'
spec = importlib.util.spec_from_file_location('b13', S13 / 'build.py'); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
B.H = H; B.T0 = datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp(); B.T1 = datetime(2026, 12, 31, tzinfo=timezone.utc).timestamp()
B.NAME.update({k: k for k in ('donchian-scalper', 'range-breakout-gold', 'nq-box-b2', 'btc-gold-breakout', 'gold-nightfollow-b')})
import sys
PKGN = sys.argv[1] if len(sys.argv) > 1 else 'Steady12'; OUT = '' if PKGN == 'Steady12' else '-CUR'   # 2026-12-30: python build.py Best1Step -> INPUTS-WEEKS-CUR.json (Current 12)


def bars():
    out = {}
    for s in ('XAUUSD', 'USTEC', 'USDJPY', 'BTCUSD'):
        m = np.load(H / 'bars' / f'{s}_m1.npy'); out[s] = (m[:, 0].astype(np.int64), m[:, 4])
    return out


B.bars = bars
W = B.load('wf', B.B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = bars(); allc = []; info = {}
keys = [e['key'] for e in json.loads((B.B / '_00 Live profiles/Packages' / PKGN / 'Package.json').read_text(encoding='utf-8-sig'))['entries']]
for key in keys:
    if not (H / 'native' / key / 'trades.json.gz').exists(): print('MISSING', key); continue
    cs, st, med = B.lane(key, W, BR); allc += cs; r = [B.R(c) for c in cs]
    info[key] = dict(trades=len(cs), R=round(sum(r), 2), transform=st); print(f'{key:38s} {len(cs):3d} R {sum(r):+6.2f} {st}', flush=True)
allc.sort(key=lambda c: (c['op'], c['ea']))
(H / f'INPUTS-WEEKS{OUT}.json').write_text(json.dumps(dict(window=['2026-12-01', '2026-12-31'], _note='Steady 12 FIRM-STEADY12-20261229-NAS14 no-guard package, Exness Model 4, Nasdaq DI ON', candidates=allc),
                                                separators=(',', ':')), encoding='utf-8')
(H / f'LANES{OUT}.json').write_text(json.dumps(info, indent=1)); print('stream', len(allc))
