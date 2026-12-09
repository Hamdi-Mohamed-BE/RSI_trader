"""Pipeline random-entry control (robustness.random_entry_control: 200 copies, same side / clock time / holding time on random days, p <= 0.10).
ORB: real stop distance (ORB_ENTRY journal lines, in order) and the 10R target; r = net / (loss at the stop).
VWAP: no stop -> every trade measured in units of 50% of the entry price (never reached), as in Noise Area Paper Raw 2026-12-04.
Copies use M5 bars from the read-only USTEC M1 export (Index IBS Frequency Raw 2026-12-03/bars) and pay the real average cost."""
import gzip, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); import robustness  # noqa: E402
ep = lambda s: int(datetime.fromisoformat(s[:19]).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
ENT = re.compile(r'ORB_ENTRY (buy|sell) e=([\d.]+) sl=([\d.]+)')
m = np.load(H.parent / 'Index IBS Frequency Raw 2026-12-03' / 'bars' / 'USTEC_m1.npy'); k = (m[:, 0] // 300).astype(np.int64)
idx = np.flatnonzero(np.r_[True, k[1:] != k[:-1]]); bars = [(int(k[s] * 300), float(m[s, 1]), float(m[s:e, 2].max()), float(m[s:e, 3].min()), float(m[e - 1, 4]))
                                                          for s, e in zip(idx, list(idx[1:]) + [len(m)])]
out = {}
for v in sys.argv[1:] or ('ORB', 'ORBX', 'VWAP', 'VWAP5'):
    d = H / 'native' / f'nw-USTEC-{v}-all'
    if not (d / 'trades.json.gz').exists(): continue
    T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time']); tr = []; costs = []
    stops = [abs(float(a) - float(b)) for _, a, b in ENT.findall(gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'ignore'))] if v.startswith('ORB') else None
    if stops is not None and len(stops) == 2 * len(T): stops = stops[::2]   # journal holds each line twice
    if stops is not None: assert len(stops) == len(T), (v, len(stops), len(T))
    for i, t in enumerate(T):
        side = 1 if t['side'] == 'Long' else -1; o = t['open_price']; mv = side * (t['close_price'] - o)
        ppl = t['gross_profit'] / (mv * t['volume']) if abs(mv) > 1e-9 and t['volume'] > 0 else None
        st = stops[i] if stops else 0.5 * o; unit = st * t['volume'] * ppl if ppl else None
        r = t['net_profit'] / unit if unit else mv / st
        tr.append(dict(open_epoch=ep(t['open_time']), side=side, stop=st, target=10 * st if stops else None, hold_seconds=ep(t['close_time']) - ep(t['open_time']), r=r))
        if unit: costs.append(abs(t['total_costs']) / unit)
    rc = robustness.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=float(np.mean(costs)) if costs else 0.0)
    out[f'USTEC-{v}'] = {a: b for a, b in rc.items() if a not in ('copies_totals', 'totals')}; print(v, json.dumps(out[f'USTEC-{v}'])[-300:], flush=True)
old = json.loads((H / 'CONTROLS.json').read_text()) if (H / 'CONTROLS.json').exists() else {}
old.update(out); (H / 'CONTROLS.json').write_text(json.dumps(old, indent=1), encoding='utf-8')
