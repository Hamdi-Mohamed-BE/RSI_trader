import gzip, json
from datetime import datetime
import numpy as np
from engine import load, run, RAW, H
E = load(); YP = H.parent / 'YouTube Pair 2026-12-23/native'
for k, rev in (('LW', 0), ('LW_REV', 1)):
    c = list(RAW); c[12] = rev; R = run(E, [c])[0]
    T = json.loads(gzip.open(YP / f'nw-USTEC.dkm1-{k}-all/trades.json.gz').read())
    nat = {}
    for t in T:
        d = str(datetime.fromisoformat(t['open_time'].replace('.', '-', 2)).date()); nat.setdefault(d, []).append(((1 if t['side'] == 'Long' else -1), (t['net_profit'] - 0.625 * t['volume']) / (0.01 * t['open_price'] * t['volume'])))
    eng = {str(E['days'][i]): R[i][~np.isnan(R[i])] for i in range(len(R)) if (~np.isnan(R[i])).any()}
    both = set(nat) & set(eng); diff = [sum(r for _, r in nat[d]) - eng[d].sum() for d in both]
    print(k, 'engine trades', int((~np.isnan(R)).sum()), 'R', round(float(np.nansum(R)), 1), '| MT5 trades', len(T), 'R', round(sum(r for v in nat.values() for _, r in v), 1),
          '| same days', len(both), 'only MT5', len(set(nat) - set(eng)), 'only engine', len(set(eng) - set(nat)), '| median |diff|', round(float(np.median(np.abs(diff))), 4), 'big', sum(abs(x) > 0.2 for x in diff))
