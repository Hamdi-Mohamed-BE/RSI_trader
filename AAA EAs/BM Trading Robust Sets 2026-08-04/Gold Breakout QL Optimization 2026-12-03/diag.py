import gzip, json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import engine as E
H = Path(__file__).resolve().parent; RAWS = H.parent / 'Gold Breakout QuantLaunch Raw 2026-12-03/native-m4'
D = E.Data(); T = sorted(json.loads(gzip.open(RAWS / 'nw-XAUUSD-MAIN-5y/trades.json.gz').read()), key=lambda t: t['close_time']); bal = 1e5; nat = {}
for t in T:
    nat[t['open_time'][:16] + t['side'][0]] = dict(r=t['net_profit'] / (0.01 * bal), why=(t['exit_comment'] or '')[:2], op=t['open_price'], cp=t['close_price'], v=t['volume'], ct=t['close_time']); bal += t['net_profit']
tr = E.run(D, E.RAW, '2021-11-28', '2026-11-28'); d = defaultdict(list); big = []
for i in range(len(tr['r'])):
    k = datetime.fromtimestamp(int(tr['op'][i]), timezone.utc).strftime('%Y-%m-%dT%H:%M') + ('L' if tr['side'][i] > 0 else 'S')
    if k in nat:
        n = nat[k]; ew = {0: 'sl', 1: 'tp', 2: 'fl', 3: 'en'}[int(tr['why'][i])]; d[(n['why'] or 'fl', ew)].append(tr['r'][i] - n['r'])
        big.append((tr['r'][i] - n['r'], k, n, ew, float(tr['r'][i]), float(tr['entry'][i]), float(tr['exit'][i]), float(tr['dist'][i]), datetime.fromtimestamp(int(tr['cl'][i]), timezone.utc).isoformat()))
for k, v in sorted(d.items(), key=lambda x: -len(x[1])): print(k, len(v), round(sum(v), 2), round(float(np.mean(v)), 4))
big.sort(key=lambda x: x[0])
for b in big[:6]: print(b)
