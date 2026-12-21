"""Pipeline random-entry control (robustness.random_entry_control: 200 copies, same side / clock time / initial stop / target / holding time on random days, p <= 0.10)
for MAIN. Stop / target distances from the EA's DCS_ENTRY journal lines (in order). Copies use M1 bars from the read-only export in
`Gold Breakout QL Optimization 2026-12-03/bars/XAUUSD_m1.npy` and pay the real average cost in R. Copies keep the fixed 0.5% / 1.0% stop and target and exit at the
real holding time (no trailing stop)."""
import gzip, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); import robustness  # noqa: E402
ep = lambda s: int(datetime.fromisoformat(s[:19]).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
m = np.load(H.parent / 'Gold Breakout QL Optimization 2026-12-03' / 'bars' / 'XAUUSD_m1.npy')
bars = [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4])) for r in m]
print('bars', datetime.fromtimestamp(bars[0][0], timezone.utc), datetime.fromtimestamp(bars[-1][0], timezone.utc))
out = {}
for v in ('MAIN', 'NOTRAIL'):
    d = H / 'native' / f'nw-XAUUSD-{v}-all'
    T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    J = [(float(a), float(b), float(c)) for a, b, c in re.findall(r'DCS_ENTRY \w+ side=-?1 e=([\d.]+) sl=([\d.]+) tp=([\d.]+)', gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'))]
    n = len(J) // 2 if len(J) == 2 * len(T) else len(J); J = J[:n]
    assert len(J) == len(T), (v, len(J), len(T))
    bal = 10000.0; tr = []; costs = []
    for t, (e, sl, tp) in zip(T, J):
        u = 0.01 * bal; tr.append(dict(open_epoch=ep(t['open_time']), side=1 if t['side'] == 'Long' else -1, stop=abs(e - sl), target=abs(tp - e), hold_seconds=ep(t['close_time']) - ep(t['open_time']), r=t['net_profit'] / u))
        costs.append(abs(t['total_costs']) / u); bal += t['net_profit']
    rc = robustness.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=float(np.mean(costs)))
    out[v] = {k2: v2 for k2, v2 in rc.items() if k2 not in ('copies_totals', 'totals')}; print(v, json.dumps(out[v])[-400:], flush=True)
(H / 'CONTROLS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
