"""2026-12-24 owner: "account starts at 100k, never withdraw anything, show the accumulated balance month by month". One account 2026-01-01 -> 2026-12-15, current 12 EAs, guarded + no guard,
0.5% of CURRENT balance (compounds). Engine = week.py run() (as month.py). The lock point of FTMO 1-Step's 10% EOD trailing max loss is NOT confirmed (FTMO Phase Rules 2026-12-21/RULES.md):
  TRAIL = floor keeps trailing (highest EOD balance - $10k)  [week.py as written];  LOCK = floor stops at the start balance ($100k) [fullpath.py convention: min(hwm - 10%, C)].
After a breach the account stops (shown). python cont.py [CUR|PA|PB] -> CONT2026[-PA|-PB].json"""
import json, sys
from datetime import datetime
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
PROF = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ('CUR', 'PA', 'PB') else 'CUR'
INP = H / 'INPUTS-WEEK.json' if PROF == 'CUR' else B / f'Three Profiles 2026-12-24/INPUTS-{PROF}.json'
SUF = '' if PROF == 'CUR' else f'-{PROF}'
P = B / 'Best 1-Step Last Week 2026-12-20/week.py'; base = P.read_text(encoding='utf-8')
assert base.count("(H / 'INPUTS-WEEK.json')") == 1; base = base.replace("(H / 'INPUTS-WEEK.json')", '(INP)')
old = "        elif e <= hwm - 0.10 * C + 1e-8: failed = dict(kind='trailing 10%', t=t, equity=round(e, 2))"; assert base.count(old) == 1
out = {}
for mode, src in (('TRAIL', base), ('LOCK', base.replace(old, "        elif e <= min(hwm - 0.10 * C, C) + 1e-8: failed = dict(kind='max loss (floor locked at start balance)', t=t, equity=round(e, 2))"))):
    G = dict(__name__='wk', __file__=str(P)); exec(compile(src, f'week_{mode}', 'exec'), G); G['H'] = H; G['INP'] = INP; G['SPEC'].update({'UK100': dict(minimum=0.05, step=0.01), 'ETHUSD': dict(minimum=0.1, step=0.01), 'DE30': dict(minimum=0.07, step=0.01)})
    G['A'] = datetime(2026, 1, 1, tzinfo=G['PR']).timestamp(); G['Z'] = datetime(2026, 12, 15, tzinfo=G['PR']).timestamp()
    for g in (True, False):
        r = G['run'](100000, g); me, lo, n, R = {}, {}, {}, {}
        for k, v in r['day_end_balance'].items(): me[k[:7]] = v
        for k, v in r['day_low_equity'].items(): lo[k[:7]] = min(lo.get(k[:7], 1e18), v)
        for x in r['trades']: m = G['pday'](x['cl'] or G['Z'] - 1).strftime('%Y-%m'); n[m] = n.get(m, 0) + 1; R[m] = R.get(m, 0) + x['R']
        out[f"{mode}_{'guard' if g else 'noguard'}"] = dict(failed=r['failed'], failed_day=G['pday'](r['failed']['t']).isoformat() if r['failed'] else None, end_balance=r['end_balance'],
            months={m: dict(end_balance=me[m], low_equity=round(lo[m], 2), trades=n.get(m, 0), R=round(R.get(m, 0), 2)) for m in sorted(me)})
(H / f'CONT2026{SUF}.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
for k, v in out.items():
    print(k, v['failed_day'], v['failed'], v['end_balance'])
    for m, x in v['months'].items(): print('  ', m, x)
