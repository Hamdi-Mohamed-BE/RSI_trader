"""Pipeline random-entry control (robustness.random_entry_control: 200 copies, same side / clock time / initial stop distance / holding time on random days, p <= 0.10)
for MAIN / EXIT / US500 / US30. Initial stop distance = |entry - sl| from the EA's VND_ENTRY journal lines (in order). Copies use M5 bars from the read-only M1 exports in
`Index IBS Frequency Raw 2026-12-03/bars/` and pay the real average cost in R. Copies exit at the real holding time (no trailing stop): conservative for EXIT, approximate for MAIN."""
import gzip, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); import robustness  # noqa: E402
ep = lambda s: int(datetime.fromisoformat(s[:19]).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
RUNS = {'USTEC': ('MAIN', 'EXIT'), 'US500': ('MAIN',), 'US30': ('MAIN',)}; out = {}
for sym, keys in RUNS.items():
    m = np.load(H.parent / 'Index IBS Frequency Raw 2026-12-03' / 'bars' / f'{sym}_m1.npy'); k = (m[:, 0] // 300).astype(np.int64)
    idx = np.flatnonzero(np.r_[True, k[1:] != k[:-1]]); bars = [(int(k[s] * 300), float(m[s, 1]), float(m[s:e, 2].max()), float(m[s:e, 3].min()), float(m[e - 1, 4])) for s, e in zip(idx, list(idx[1:]) + [len(m)])]
    for v in keys:
        d = H / 'native' / f'nw-{sym}-{v}-all'
        if not (d / 'trades.json.gz').exists(): continue
        T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
        J = [(float(a), float(b)) for a, b in re.findall(r'VND_ENTRY \w+ e=([\d.]+) sl=([\d.]+)', gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'))]
        n = len(J) // 2 if len(J) == 2 * len(T) else len(J); J = J[:n]              # the journal can repeat the tester log
        assert len(J) == len(T), (sym, v, len(J), len(T))
        bal = 10000.0; tr = []; costs = []
        for t, (e, sl) in zip(T, J):
            u = 0.01 * bal; tr.append(dict(open_epoch=ep(t['open_time']), side=1 if t['side'] == 'Long' else -1, stop=abs(e - sl), target=None, hold_seconds=ep(t['close_time']) - ep(t['open_time']), r=t['net_profit'] / u))
            costs.append(abs(t['total_costs']) / u); bal += t['net_profit']
        rc = robustness.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=float(np.mean(costs)))
        out[f'{sym}-{v}'] = {k2: v2 for k2, v2 in rc.items() if k2 not in ('copies_totals', 'totals')}; print(sym, v, json.dumps(out[f'{sym}-{v}'])[-300:], flush=True)
(H / 'CONTROLS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
