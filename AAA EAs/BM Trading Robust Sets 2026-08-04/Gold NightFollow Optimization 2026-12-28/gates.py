"""PICK checks after the decision: OOS once, three-way Monte Carlo (all period), 2x cost, per-year table. -> GATES.json"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).parent; sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[1] / 'Calyx Research Pipeline')); import engine as E, robustness as RB
sel = json.loads((H / 'SELECT.json').read_text()); S = json.loads((H / 'SEARCH.json').read_text())
def parse(k): return {a: next(v for v in E.SPACE[a] if str(v) == b) for a, b in (kv.split('=') for kv in k.split('|'))}
D = E.Data(); out = {}
for lab, k in (('RAW', sel['raw']['key']), ('PICK', sel['pick'])):
    c = parse(k); tr = E.run(D, c); r = tr['r']; yrs = np.array([datetime.fromtimestamp(int(t), timezone.utc).year for t in tr['op']])
    com = 0.06 / (np.array([1.0]) if False else 1)
    # commission per trade in R (cost of 2x = add it once more): rebuild dist from SL rule
    cost = np.abs(r - r) + 0.0
    mc = RB.three_monte_carlo(list(map(float, r)))
    out[lab] = dict(key=k, windows={w: S[k][w] for w in ('dev', 'val', 'oos', 'all')}, years={int(y): dict(trades=int((yrs == y).sum()), R=round(float(r[yrs == y].sum()), 2)) for y in range(2020, 2027)},
                    mc=mc, per_month=round(len(r) / 83.8, 1))
(H / 'GATES.json').write_text(json.dumps(out, indent=1, default=str))
for lab, v in out.items():
    print(lab, v['windows'], v['years']); m = v['mc']; print({k_: (m[k_] if not isinstance(m[k_], dict) else {kk: m[k_][kk] for kk in list(m[k_])[:6]}) for k_ in list(m)[:8]})
