"""Parity: engine raw MAIN vs native Model 4 MAIN (5y, 3y) from the raw study. PLAN gate: >= 95% same entry day + side, total R within 15% (or 10 R)."""
import gzip, json, sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import engine as E
H = Path(__file__).resolve().parent; RAWS = H.parent / 'Gold Breakout QuantLaunch Raw 2026-12-03/native-m4'
D = E.Data(); out = {}
for w, a in (('5y', '2021-11-28'), ('3y', '2023-11-28')):
    T = sorted(json.loads(gzip.open(RAWS / f'nw-XAUUSD-MAIN-{w}' / 'trades.json.gz').read()), key=lambda t: t['close_time']); bal = 1e5; nat = []
    for t in T: nat.append((t['open_time'][:16], 1 if t['side'] == 'Long' else -1, t['net_profit'] / (0.01 * bal))); bal += t['net_profit']
    tr = E.run(D, E.RAW, a, '2026-11-28')
    eng = [(datetime.fromtimestamp(int(o), timezone.utc).strftime('%Y-%m-%dT%H:%M'), int(s), float(r)) for o, s, r in zip(tr['op'], tr['side'], tr['r'])]
    key = lambda x: (x[0][:10], x[1]); ce = Counter(key(x) for x in eng); cn = Counter(key(x) for x in nat)
    same_day_side = sum(min(v, ce[k]) for k, v in cn.items()) / len(nat)
    exact_min = len(set(x[0] + str(x[1]) for x in nat) & set(x[0] + str(x[1]) for x in eng)) / len(nat)
    rn = sum(x[2] for x in nat); re_ = sum(x[2] for x in eng)
    why = Counter(int(x) for x in tr['why'])
    out[w] = dict(native_trades=len(nat), engine_trades=len(eng), same_day_side=round(same_day_side * 100, 1), same_minute_side=round(exact_min * 100, 1),
                  native_r=round(rn, 1), engine_r=round(re_, 1), diff_pct=round((re_ - rn) / abs(rn) * 100, 1), engine_exits=dict(why),
                  stats=E.stats(tr, a, '2026-11-28'))
    out[w]['pass'] = out[w]['same_day_side'] >= 95 and (abs(re_ - rn) <= 0.15 * abs(rn) or abs(re_ - rn) <= 10)
    print(w, out[w], flush=True)
(H / 'PARITY.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
