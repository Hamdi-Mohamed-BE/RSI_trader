"""Parity: engine RAW vs native Model 4 BOTH / SWING / MOM (Twin Continuation Raw 2026-12-04/native). Gates in PLAN.md."""
import gzip, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from engine import Engine, RAW, stats
H = Path(__file__).resolve().parent; NAT = H.parent / 'Twin Continuation Raw 2026-12-04' / 'native'
ep = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
floor = float(sys.argv[1]) if len(sys.argv) > 1 else None
E = Engine(floor); out = {}
for v, p in (('BOTH', {}), ('SWING', dict(mom=False)), ('MOM', dict(swing=False))):
    T = sorted(json.loads(gzip.open(NAT / f'nw-USTEC-{v}-all' / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    bal = 1e4; nat = []
    for t in sorted(T, key=lambda t: t['close_time']): pass
    cl = sorted((t['close_time'], t['net_profit']) for t in T)
    for t in T:
        b = 1e4 + sum(n for c, n in cl if c <= t['open_time']); nat.append((ep(t['open_time']), 1 if t['side'] == 'Long' else -1, t['net_profit'] / (0.01 * b), t['entry_comment']))
    R = E.run(p, '2019-07-16', '2026-11-28')
    eng = list(zip(R['t'].tolist(), R['side'].tolist(), R['r'].tolist(), R['setup'].tolist()))
    et = np.array([x[0] for x in eng]); used = set(); match = 0; pairs = []
    for (t0, s0, r0, c0) in nat:
        j = np.searchsorted(et, t0 - 120)
        while j < len(et) and et[j] <= t0 + 120:
            if j not in used and eng[j][1] == s0: used.add(j); match += 1; pairs.append((r0, eng[j][2], c0)); break
            j += 1
    nr = sum(x[2] for x in nat); er = float(R['r'].sum())
    pr = np.array([(a, b) for a, b, _ in pairs])
    by = {c: (sum(1 for x in nat if x[3] == c), int((R['setup'] == (0 if c == 'TC_SW' else 1)).sum()),
              round(sum(x[2] for x in nat if x[3] == c), 1), round(float(R['r'][R['setup'] == (0 if c == 'TC_SW' else 1)].sum()), 1)) for c in ('TC_SW', 'TC_MOM')}
    out[v] = dict(native_trades=len(nat), engine_trades=len(eng), matched=match, matched_pct=round(100 * match / len(nat), 1), native_r=round(nr, 1), engine_r=round(er, 1),
                  r_diff_pct=round(100 * (er - nr) / abs(nr), 1), matched_mean_dr=round(float((pr[:, 1] - pr[:, 0]).mean()), 4) if len(pr) else None,
                  matched_corr=round(float(np.corrcoef(pr[:, 0], pr[:, 1])[0, 1]), 3) if len(pr) > 2 else None, by_setup_nat_eng_n_r=by,
                  gate=match / len(nat) >= 0.90 and (abs(er - nr) <= 0.15 * abs(nr) or abs(er - nr) <= 10))
    print(v, out[v], flush=True)
(H / 'PARITY.json').write_text(json.dumps(dict(spread_floor=floor, results=out), indent=1), encoding='utf-8')
