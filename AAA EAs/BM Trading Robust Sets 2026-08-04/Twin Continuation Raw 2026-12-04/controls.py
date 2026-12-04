"""Pipeline random-entry control (robustness.random_entry_control: 200 copies, same side / clock time / stop / target / holding time on random days,
p <= 0.10) for BOTH, SWING and MOM. Stop and target distances from the EA's TC_ENTRY journal lines; M5 bars built from the exported USTEC M1 bars
(reused from `Index IBS Frequency Raw 2026-12-03/bars/USTEC_m1.npy`, read-only export). Swing trades exit at the real holding time (15:45 CT or
target / stop), momentum at the real time (14:50 CT or stop)."""
import gzip, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); import robustness  # noqa: E402
ep = lambda s: int(datetime.fromisoformat(s.replace('.', '-')).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
m = np.load(H.parent / 'Index IBS Frequency Raw 2026-12-03' / 'bars' / 'USTEC_m1.npy'); k = (m[:, 0] // 300).astype(np.int64)
idx = np.flatnonzero(np.r_[True, k[1:] != k[:-1]]); bars = []
for s, e in zip(idx, list(idx[1:]) + [len(m)]):
    bars.append((int(k[s] * 300), float(m[s, 1]), float(m[s:e, 2].max()), float(m[s:e, 3].min()), float(m[e - 1, 4])))
out = dict(bars=f'USTEC M5 from M1 {datetime.fromtimestamp(bars[0][0], timezone.utc):%Y-%m-%d} -> {datetime.fromtimestamp(bars[-1][0], timezone.utc):%Y-%m-%d}')
for v in ('BOTH', 'SWING', 'MOM'):
    d = H / 'native' / f'nw-USTEC-{v}-all'; T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    j = gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'); seen = {}
    for x in re.finditer(r'(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)\s+TC_ENTRY (TC_\w+) (buy|sell) e=([\d.]+) sl=([\d.]+) tp=([\d.]+)', j):
        seen.setdefault(x.group(1), (x.group(2), float(x.group(4)), float(x.group(5)), float(x.group(6))))   # the journal holds two log copies
    E = [seen[q] for q in sorted(seen)]
    assert len(E) == len(T), (v, len(E), len(T))
    cl = sorted((t['close_time'], t['net_profit']) for t in T); tr = []; costs = []
    for t, (setup, e, sl, tp) in zip(T, E):
        assert t['entry_comment'] == setup, (t['open_time'], setup)
        b = 1e4 + sum(n for c, n in cl if c <= t['open_time']); u = 0.01 * b
        tr.append(dict(open_epoch=ep(t['open_time']), side=1 if t['side'] == 'Long' else -1, stop=abs(e - sl), target=abs(tp - e) if tp > 0 else None,
                       hold_seconds=ep(t['close_time']) - ep(t['open_time']), r=t['net_profit'] / u)); costs.append(abs(t['total_costs']) / u)
    rc = robustness.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=float(np.mean(costs)))
    out[v] = {k2: v2 for k2, v2 in rc.items() if k2 not in ('copies_totals', 'totals')}; print(v, json.dumps(out[v])[-300:], flush=True)
(H / 'CONTROLS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
