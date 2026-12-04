"""Engine vs native raw MAIN / T10 / T30 (PLAN.md parity gate). uv run --with numba python parity.py"""
import gzip, json
from datetime import datetime, timezone
from pathlib import Path
import engine as E
H = Path(__file__).resolve().parent; RAWN = H.parent / 'Nasdaq IBS Riptide Raw 2026-12-03/native'
D = E.Data(); out = {}
for name, c in (('MAIN', E.MAIN), ('T10', E.RAW), ('T30', E.T30)):
    T = sorted(json.loads(gzip.open(RAWN / f'nw-USTEC-{name}-all/trades.json.gz').read()), key=lambda t: t['close_time']); bal = 1e5; nr = []
    for t in T: nr.append(t['net_profit'] / (0.01 * bal)); bal += t['net_profit']
    tr = E.run(D, c); ed = {datetime.fromtimestamp(int(x), timezone.utc).strftime('%Y-%m-%d') for x in tr['op']}
    nd = [t['open_time'][:10] for t in T]; same = sum(d in ed for d in nd)
    out[name] = dict(native=len(T), engine=len(tr['r']), same_entry_day_pct=round(100 * same / len(T), 1), native_r=round(sum(nr), 1), engine_r=round(float(tr['r'].sum()), 1),
                     missing=[d for d in nd if d not in ed][:10], extra=sorted(ed - set(nd))[:10])
    R = out[name]; R['pass'] = R['same_entry_day_pct'] >= 95 and (abs(R['engine_r'] - R['native_r']) <= max(10, 0.15 * abs(R['native_r'])))
out['all_pass'] = all(v['pass'] for v in out.values() if isinstance(v, dict))
(H / 'PARITY.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))
