"""Engine parity vs the raw MT5 MAIN run (PLAN.md gate: R within 5%, >= 95% same days / sides)."""
import gzip, json
from datetime import datetime, timedelta, timezone
import numpy as np
from engine import load, run, RAW, H
E = load(); R = run(E, [RAW])[0]; days = list(E['days'])
eng = {days[i]: R[i] for i in range(len(days)) if not np.isnan(R[i])}
T = json.loads(gzip.open(H.parent / 'DAX 5am Box Raw 2026-12-23/native/nw-DE30.exm1-MAIN-all/trades.json.gz').read())
nat = {}
for t in T:
    nat[t['open_time'][:10]] = (t['net_profit'] - 0.623 * t['volume']) / 100
both = set(eng) & set(nat); dif = np.array([nat[d] - eng[d] for d in both])
print('engine', len(eng), round(sum(eng.values()), 1), '| MT5', len(nat), round(sum(nat.values()), 1), '| same', len(both), 'only MT5', sorted(set(nat) - set(eng))[:8], 'only eng', sorted(set(eng) - set(nat))[:8],
      '| median |diff|', round(float(np.median(abs(dif))), 4), 'big', int((abs(dif) > 0.1).sum()))
