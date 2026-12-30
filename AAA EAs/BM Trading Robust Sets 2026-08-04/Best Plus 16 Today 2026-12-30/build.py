"""Stream of the 18 Best Plus 16 native runs on the SHIFTED FTMO bars (run.py; times = real - 7 days) with the shared builder of Best 1-Step 13 Since 2019 (FIFO positions,
1R = entry order S/L, weekend / holiday flat, 5-minute marks from bars/*.npy). Symbols renamed *.fs7 -> canonical. Window shifted 2026-11-23 -> 2026-12-24. -> INPUTS-TODAY.json"""
import importlib.util, json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; S13 = H.parent / 'Best 1-Step 13 Since 2019 2026-12-15'
spec = importlib.util.spec_from_file_location('b13', S13 / 'build.py'); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
B.H = H; B.T0 = datetime(2026, 11, 23, tzinfo=timezone.utc).timestamp(); B.T1 = datetime(2026, 12, 24, tzinfo=timezone.utc).timestamp()
B.NAME.update({k: k for k in ('donchian-scalper', 'range-breakout-gold', 'nq-box-b2', 'btc-gold-breakout', 'gold-nightfollow-b', 'nq-box-a1', 'noise-band-nasdaq',
                              'usdjpy-breakout-nyc', 'usdjpy-breakout-daily')})
REN = {'US100.fs7': 'USTEC', 'XAUUSD.fs7': 'XAUUSD', 'USDJPY.fs7': 'USDJPY', 'BTCUSD.fs7': 'BTCUSD', 'US500.fs7': 'US500'}
_pos = B.positions
def positions(key):
    P = _pos(key)
    for p in P: p['sym'] = REN.get(p['sym'], p['sym'])
    return P
B.positions = positions
def bars():
    out = {}
    for s, f in (('XAUUSD', 'XAUUSD'), ('USTEC', 'US100'), ('USDJPY', 'USDJPY'), ('BTCUSD', 'BTCUSD')):
        m = np.load(H / 'bars' / f'{f}_m1.npy'); out[s] = (m[:, 0].astype(np.int64), m[:, 4])
    return out
B.bars = bars
W = B.load('wf', B.B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = bars(); allc = []; info = {}
keys = [e['key'] for e in json.loads((B.B / '_00 Live profiles/Packages/BestPlus16/Package.json').read_text(encoding='utf-8-sig'))['entries']]
for key in keys:
    if not (H / 'native' / key / 'trades.json.gz').exists(): print('MISSING', key); continue
    cs, st, med = B.lane(key, W, BR); allc += cs; r = [B.R(c) for c in cs]
    info[key] = dict(trades=len(cs), R=round(sum(r), 2), transform=st); print(f'{key:38s} {len(cs):3d} R {sum(r):+6.2f} {st}', flush=True)
allc.sort(key=lambda c: (c['op'], c['ea']))
(H / 'INPUTS-TODAY.json').write_text(json.dumps(dict(window=['2026-11-23', '2026-12-24'], _note='Best Plus 16 no-guard package on FTMO bars shifted -7 d, Model 1, Nasdaq DI ON', candidates=allc),
                                    separators=(',', ':')), encoding='utf-8')
(H / 'LANES.json').write_text(json.dumps(info, indent=1)); print('stream', len(allc))
