"""2026-12-26 owner: "show me each profile we have best vs worst month, best vs worst year and day and week". Profile streams 2020-01-01 -> 2026-12-15 (closed trades by close time,
weekend / holiday flat, costs in, 1R = initial stop, every EA 0.5%, no guard). % = R x 0.5% of a fixed balance (not compounded). -> EXTREMES.json"""
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
P = {'Best 1-Step 12 (installed, Nasdaq skip)': H / 'INPUTS-SK_CUR.json', 'Best Plus 16 (Exness)': H / 'INPUTS-SK_ADD16.json',
     'Steady 12': B / 'Best Profile Search 2026-12-25/INPUTS-P3_WD.json', 'Aggressive Top EAs': B / 'Aggressive Top EAs 2026-12-24/INPUTS-AGG.json',
     'Profile A (search version)': B / 'Three Profiles 2026-12-24/INPUTS-PA.json', 'Profile B (search version)': B / 'Three Profiles 2026-12-24/INPUTS-PB.json'}
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
out = {}
for name, p in P.items():
    cs = [c for c in json.loads(p.read_text())['candidates'] if datetime.fromtimestamp(c['op'], timezone.utc).year >= 2020]
    agg = {k: defaultdict(float) for k in ('day', 'week', 'month', 'year')}
    for c in cs:
        t = datetime.fromtimestamp(c['cl'] or c['op'], timezone.utc); r = R(c); iy, iw, _ = t.isocalendar()
        agg['day'][t.date().isoformat()] += r; agg['week'][f'{iy}-W{iw:02d}'] += r; agg['month'][t.strftime('%Y-%m')] += r; agg['year'][str(t.year)] += r
    o = dict(trades=len(cs), R=round(sum(R(c) for c in cs), 1))
    for k, d in agg.items():
        b = max(d, key=d.get); w = min(d, key=d.get)
        o[k] = dict(best=(b, round(d[b], 1), round(d[b] * 0.5, 1)), worst=(w, round(d[w], 1), round(d[w] * 0.5, 1)), positive_pct=round(100 * sum(v > 0 for v in d.values()) / len(d), 1), n=len(d))
    o['years_R'] = {y: round(v, 1) for y, v in sorted(agg['year'].items())}; out[name] = o
    print(name, o['trades'], o['R'], {k: (o[k]['best'], o[k]['worst'], o[k]['positive_pct']) for k in ('day', 'week', 'month', 'year')})
(H / 'EXTREMES.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
