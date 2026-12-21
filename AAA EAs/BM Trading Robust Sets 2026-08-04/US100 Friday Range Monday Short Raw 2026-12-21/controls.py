"""Pipeline random-entry control (robustness.random_entry_control: 200 copies, same side / clock time / initial stop / holding time on random days, no target, p <= 0.10)
for G4_MAIN (US100 Friday Range Monday Short). Entry / stop / target from the EA's G4_ENTRY journal lines (in order). Bars: read-only USTEC M1 export in
`Best 1-Step Since 2019 2026-12-15/bars/USTEC_m1.npy`; copies pay the real average cost in R."""
import gzip, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); import robustness  # noqa: E402
ep = lambda s: int(datetime.fromisoformat(s[:19]).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
m = np.load(H.parent / 'Best 1-Step Since 2019 2026-12-15' / 'bars' / 'USTEC_m1.npy')
bars = [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4])) for r in m]
print('bars', datetime.fromtimestamp(bars[0][0], timezone.utc), datetime.fromtimestamp(bars[-1][0], timezone.utc))
out = {}
for v in ('G4_MAIN',):
    d = H / 'native' / f'nw-USTEC-{v}-all'
    T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    J = [(float(a), float(b), float(t_)) for a, b, t_ in re.findall(r'G4_ENTRY e=([\d.]+) sl=([\d.]+) tp=([\d.]+)', gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'))]
    n = len(J) // 2 if len(J) == 2 * len(T) else len(J); J = J[:n]
    assert len(J) == len(T), (v, len(J), len(T))
    bal = 10000.0; tr = []; costs = []
    for t, (e, sl, tp) in zip(T, J):
        u = 0.01 * bal; tr.append(dict(open_epoch=ep(t['open_time']), side=1 if t['side'] == 'Long' else -1, stop=abs(e - sl), target=abs(e - tp),
                                       hold_seconds=ep(t['close_time']) - ep(t['open_time']), r=t['net_profit'] / u))
        costs.append(abs(t['total_costs']) / u); bal += t['net_profit']
    rc = robustness.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=float(np.mean(costs)))
    out[v] = {k2: v2 for k2, v2 in rc.items() if k2 not in ('copies_totals', 'totals')}; print(v, json.dumps(out[v])[-400:], flush=True)
(H / 'CONTROLS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
