"""Pipeline random-entry control for E8 (robustness.random_entry_control: 200 copies, same side / clock time / holding time on random days, p <= 0.10).
No stop: a never-hit stop (10x price) and r in that unit for both real and copies, so the p-value is unchanged; price-only on both sides (costs and swap excluded).
Bars: read-only USTEC M1 export of `Best 1-Step Since 2019 2026-12-15/bars/USTEC_m1.npy` (ends 2026-12-14; later trades excluded). Also costs/swap split and price-only buy & hold."""
import gzip, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); import robustness  # noqa: E402
ep = lambda s: int(datetime.fromisoformat(s[:19]).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
m = np.load(H.parent / 'Best 1-Step Since 2019 2026-12-15' / 'bars' / 'USTEC_m1.npy')
bars = [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4])) for r in m]; END = bars[-1][0]
out = {}
for v in ('E8_MAIN', 'E8_OC'):
    d = H / 'native' / f'nw-USTEC-{v}-all'
    if not (d / 'trades.json.gz').exists(): continue
    T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    tr = []
    for t in T:
        if ep(t['open_time']) >= END - 86400: continue
        stop = t['open_price'] * 10.0
        tr.append(dict(open_epoch=ep(t['open_time']), side=1, stop=stop, target=None, hold_seconds=ep(t['close_time']) - ep(t['open_time']), r=(t['close_price'] - t['open_price']) / stop))
    rc = robustness.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=0.0)
    gross = sum(t['gross_profit'] if 'gross_profit' in t else t['net_profit'] - t['total_costs'] for t in T)
    out[v] = dict({k: x for k, x in rc.items() if k not in ('copies_totals', 'totals')}, net_usd=round(sum(t['net_profit'] for t in T), 2),
                  costs_usd=round(sum(t['total_costs'] for t in T), 2), swap_usd=round(sum(t.get('swap', 0) for t in T), 2), commission_usd=round(sum(t.get('commission', 0) for t in T), 2))
    print(v, json.dumps(out[v])[-500:], flush=True)
def bh(a, b):
    x = m[(m[:, 0] >= ep(a)) & (m[:, 0] < ep(b))][:, 4]; pk = np.maximum.accumulate(x)
    return dict(return_pct=round(100 * (x[-1] / x[0] - 1), 2), max_dd_pct=round(100 * float(np.max(1 - x / pk)), 2))
W = {'all': ('2019-07-16', '2026-12-15'), 'dev': ('2019-07-16', '2023-12-19'), 'val': ('2023-12-19', '2024-12-19'), 'oos': ('2024-12-19', '2026-12-15')}
out['buy_hold_price_only'] = {k: bh(*v) for k, v in W.items()}; print('BUY_HOLD', out['buy_hold_price_only'])
(H / 'CONTROLS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
