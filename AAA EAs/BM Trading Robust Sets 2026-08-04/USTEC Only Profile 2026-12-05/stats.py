"""Stream stats (R units, 1R = each trade's stop) BASE vs +NA, windows as the earlier lane studies. Run: uv run python stats.py"""
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent
W = {'all': ('2021-10-07', '2026-10-06'), 'dev': ('2021-10-07', '2023-10-06'), 'val': ('2023-10-06', '2024-10-06'), 'oos': ('2024-10-06', '2026-10-06'), 'last12m': ('2025-10-06', '2026-10-06')}
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
ep = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp()  # noqa: E731
out = {}
for n in ('NEWNF', 'U4', 'U5', 'U8'):
    D = json.loads((H / f'INPUTS-{n}.json').read_text()); t1 = D['year_end_exclusive_epoch']
    for w, (a, b) in W.items():
        C = sorted([c for c in D['candidates'] if ep(a) <= (c['cl'] or t1 - 1) < ep(b)], key=lambda c: c['cl'] or t1 - 1); r = [R(c) for c in C]
        mon = (ep(b) - ep(a)) / 86400 / 30.4375; eq = pk = dd = 0.0; day = defaultdict(float)
        for c, x in zip(C, r):
            eq += x; pk = max(pk, eq); dd = max(dd, pk - eq); day[datetime.fromtimestamp(c['cl'] or t1 - 1, timezone.utc).date()] += x
        g = sum(x for x in r if x > 0); l = -sum(x for x in r if x < 0)
        out[f'{n}|{w}'] = dict(trades=len(C), per_month=round(len(C) / mon, 1), per_day=round(len(C) / (mon * 21.74), 2), R=round(sum(r), 1), PF=round(g / l, 3),
                               win=round(sum(x > 0 for x in r) / len(r), 3), closed_dd_R=round(dd, 1), worst_day_R=round(min(day.values()), 2))
(H / 'STATS.json').write_text(json.dumps(out, indent=1)); [print(k, v) for k, v in out.items()]
# daily correlation between EAs inside U8 (all window)
import statistics
D = json.loads((H / 'INPUTS-U8.json').read_text()); t1 = D['year_end_exclusive_epoch']; per = defaultdict(lambda: defaultdict(float))
for c in D['candidates']: per[c['ea']][datetime.fromtimestamp(c['cl'] or t1 - 1, timezone.utc).date()] += R(c)
days = sorted({d for v in per.values() for d in v}); eas = sorted(per); cm = {}
for i, a in enumerate(eas):
    for b in eas[i + 1:]: cm[f'{a} ~ {b}'] = round(statistics.correlation([per[a].get(d, 0) for d in days], [per[b].get(d, 0) for d in days]), 3)
lanes = {e: dict(trades=sum(1 for c in D['candidates'] if c['ea'] == e), R=round(sum(R(c) for c in D['candidates'] if c['ea'] == e), 1)) for e in eas}
json.dump(dict(stats=out, corr=cm, lanes=lanes), open(H / 'STATS.json', 'w'), indent=1); print(json.dumps(lanes)); [print(k, v) for k, v in cm.items()]
