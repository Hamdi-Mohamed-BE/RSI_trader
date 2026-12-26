import json, math
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict
H = Path(__file__).resolve().parent; B = H.parent
S = {'CUR': B / 'Aggressive Top EAs 2026-12-24/INPUTS-CUR.json', 'EDGE8': H / 'INPUTS-EDGE8.json', 'EDGE9': H / 'INPUTS-EDGE9.json'}
out = {}
for k, p in S.items():
    c = json.loads(p.read_text())['candidates']; day = defaultdict(float); yr = defaultdict(float); n = len(c)
    for x in c:
        r = (x['unit_gross'] + x['unit_commission'] + x['unit_swap']) / x['unit_risk']; dt = datetime.fromtimestamp(x['cl'] or x['op'], timezone.utc)
        day[dt.date()] += r; yr[dt.year] += r
    w = sum(v for v in day.values() if v > 0); l = -sum(v for v in day.values() if v < 0)
    rr = [(x['unit_gross'] + x['unit_commission'] + x['unit_swap']) / x['unit_risk'] for x in c]
    pf = sum(v for v in rr if v > 0) / -sum(v for v in rr if v < 0)
    eq = pk = dd = 0.0
    for d_ in sorted(day): eq += day[d_]; pk = max(pk, eq); dd = max(dd, pk - eq)
    months = 83.5
    out[k] = dict(trades=n, per_month=round(n / months, 1), per_day=round(n / (months * 21.7), 2), R=round(sum(rr), 1), pf=round(pf, 2), win=round(100 * sum(v > 0 for v in rr) / n, 1),
                  closed_dd_R=round(dd, 1), worst_day_R=round(min(day.values()), 2), years={y: round(v, 1) for y, v in sorted(yr.items())})
    print(k, out[k])
for k in ('CUR', 'EDGE8', 'EDGE9'):
    f = (B / 'BTC Pair Recheck 2026-12-25/RES-A_CUR.json') if k == 'CUR' else (H / f'RES-{k}.json')
    sm = json.loads(f.read_text())['summary']; out[k]['ftmo'] = sm
    print(k, '2024-25 starts', {a: sm['2024-2025 starts'].get(a) for a in ('pass_60', 'pass_180', 'lost', 'funded_lost_12m_pct', 'days_median')})
(H / 'STATS.json').write_text(json.dumps(out, indent=1))
