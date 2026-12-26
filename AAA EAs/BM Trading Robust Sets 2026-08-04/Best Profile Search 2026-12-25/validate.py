"""Check the search steps on ALL starts (2020-01 -> 2025-12-15, every weekday), the unseen 2024-25 starts, a BTC-lane timing shift, and the 2026 path."""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import search as se, sim
CUR = se.CUR12
V = {'CUR': CUR, 'P1_B2': CUR + ['nq-box-b2'], 'P2_B2_noN5': [x for x in CUR if x != 'nasdaq-5m-candle-momentum'] + ['nq-box-b2'],
     'P3_PICK': [x for x in CUR if x != 'nasdaq-5m-candle-momentum'] + ['nq-box-b2', 'btc-gold-breakout-ql']}
if __name__ == '__main__':
    base, P = se.pool()
    for k, eas in V.items():
        p = H / f'INPUTS-{k}.json'
        if not p.exists(): p.write_text(json.dumps(dict(base, candidates=sorted([x for e in eas for x in P[e]], key=lambda x: x['op']), _note=k + ': ' + ', '.join(eas))))
    sim.SHIFT_EAS = ('btc-gold-breakout-ql',)
    sim.RUNS = {k: (k, 3, 0, 0) for k in V}; sim.RUNS.update({'P3_btc_p7': ('P3_PICK', 3, 7, 0), 'P3_btc_m7': ('P3_PICK', 3, -7, 0)})
    for k in (sys.argv[1].split(',') if len(sys.argv) > 1 else sim.RUNS): sim.one(k, 11)
