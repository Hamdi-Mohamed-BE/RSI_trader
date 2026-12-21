"""Pipeline random-entry control (robustness.random_entry_control: 200 copies, same side / clock time / initial stop / holding time on random days, no target, p <= 0.10)
for G10_MAIN (DE40 Turnaround Tuesday). No stop: a never-hit stop (10x price) and r scaled by the same factor, so the p-value is unchanged. Bars: read-only DE30 M1 export in bars/DE30_m1.npy (export_bars.py);
copies pay the real average cost in R. Also price-only buy & hold (the benchmark EA refuses EUR symbols)."""
import gzip, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); import robustness  # noqa: E402
ep = lambda s: int(datetime.fromisoformat(s[:19]).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
m = np.load(H / 'bars' / 'DE30_m1.npy')
bars = [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4])) for r in m]
print('bars', datetime.fromtimestamp(bars[0][0], timezone.utc), datetime.fromtimestamp(bars[-1][0], timezone.utc))
out = {}
for v in ('G10_MAIN',):
    d = H / 'native' / f'nw-DE30-{v}-all'
    T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    J = [float(a) for a in re.findall(r'TT_ENTRY e=([\d.]+)', gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'))]
    J = J[:len(J) // 2] if len(J) == 2 * len(T) else J   # the harness journal holds the log twice (same as the USDJPY study)
    assert len(J) == len(T), (v, len(J), len(T))
    tr = []; costs = []
    for t, e in zip(T, J):
        k = 1000.0   # scale: stop = 10 x price (never hit); R in this unit = $-R / k (same for real and copies -> p unchanged)
        stop = e * 10.0; usd_per_point = t['volume'] * 0  # unused
        pts_per_r_unit = stop
        real_pts = (t['close_price'] - t['open_price'])
        tr.append(dict(open_epoch=ep(t['open_time']), side=1, stop=stop, target=None, hold_seconds=ep(t['close_time']) - ep(t['open_time']), r=real_pts / stop))
        costs.append(abs(t['total_costs']) / max(1e-9, t['volume']) * 0)
    rc = robustness.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=0.0)   # price-only on both sides (costs excluded from real and copies)
    out[v] = {k2: v2 for k2, v2 in rc.items() if k2 not in ('copies_totals', 'totals')}; print(v, json.dumps(out[v])[-400:], flush=True)
def bh(a, b):   # price-only buy & hold (no swap / costs): close at the first bar >= a to the last bar < b; max drawdown on M1 closes
    x = m[(m[:, 0] >= ep(a)) & (m[:, 0] < ep(b))][:, 4]; pk = np.maximum.accumulate(x)
    return dict(return_pct=round(100 * (x[-1] / x[0] - 1), 2), max_dd_pct=round(100 * float(np.max(1 - x / pk)), 2))
W = {'all': ('2019-07-16', '2026-12-19'), 'dev': ('2019-07-16', '2023-12-19'), 'val': ('2023-12-19', '2024-12-19'), 'oos': ('2024-12-19', '2026-12-19'), 'last12m': ('2025-12-19', '2026-12-19')}
out['buy_hold_price_only'] = {k: bh(*v) for k, v in W.items()}; print('BUY_HOLD', out['buy_hold_price_only'])
(H / 'CONTROLS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
