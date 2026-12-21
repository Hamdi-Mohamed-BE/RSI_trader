"""Diagnostic AFTER the decision (REJECTED_AT_VALIDATION): OOS + all years + per year for production vs the dev leaders. Writes DIAG.json."""
import json
from datetime import datetime, timezone
from pathlib import Path
import search_m as M
from search import stats, WIN
H = Path(__file__).resolve().parent; d = json.loads((H / 'DB_M.json').read_text()); st = json.loads((H / 'STAGE_M.json').read_text())
WIN['all'] = (WIN['dev'][0], WIN['oos'][1])
rows = [('Current (production, DI ON)', d[str(M.B0M)]), ('Current, DI OFF', d[str(M.B0M_OFF)])]
rows += [(f'Dev #{i+1}: ' + f['label'], d[str(tuple(f['g']))]) for i, f in enumerate(st['finalists'][:3])]
rows += [('Best DI OFF dev: ' + st['finalists'][5]['label'], d[str(tuple(st['finalists'][5]['g']))])]
ex = [r for r in d.values() if 'stop ATR x6, trail ATR x3 from 1R, no target, hold' in r['label'] and 'DI ON' in r['label']][0]; rows.append(('Smallest change (trail ATR3): ' + ex['label'], ex))
out = {}
for lab, r in rows:
    y = {}
    for yr in range(2019, 2027):
        a = datetime(yr, 1, 1, tzinfo=timezone.utc).timestamp(); b = datetime(yr + 1, 1, 1, tzinfo=timezone.utc).timestamp(); y[yr] = round(sum(t['R'] for t in r['trades'] if a <= t['op'] < b), 1)
    out[lab] = dict({w: stats(r['trades'], w) for w in ('dev', 'val', 'oos', 'all')}, years=y)
    print(lab); [print(f"   {w:4s} n {s['n']:5d} {s['pm']:5.1f}/m {s['pd']:.2f}/d R {s['R']:+7.1f} PF {s['PF']:.2f} win {s['win']:4.1f} DD {s['dd']:5.1f} R/DD {s['score']:5.2f}") for w, s in out[lab].items() if w != 'years']; print('   years', y)
(H / 'DIAG.json').write_text(json.dumps(out, indent=1))
