"""Pipeline random-entry control (200 copies, same side / clock time / holding time on random days, p <= 0.10). Real stop distance from the
ORNB_ENTRY journal lines (deduplicated), 1:1 target; r = net / (loss at the stop). Copies use M5 bars built from the read-only FTMO US100 M1 export
(Common/Files/CalyxFTMO/US100_m1.bin, UTC) and pay the real average cost."""
import gzip, json, os, re, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); import robustness  # noqa: E402
ep = lambda s: int(datetime.fromisoformat(s[:19]).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
ENT = re.compile(r'ORNB_ENTRY (buy|sell) e=([\d.]+) sl=([\d.]+)')
dt = np.dtype([('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')])
m = np.fromfile(os.path.expandvars(r'%APPDATA%\MetaQuotes\Terminal\Common\Files\CalyxFTMO\US100_m1.bin'), dtype=dt)
k = m['t'] // 300; idx = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
bars = [(int(k[s] * 300), float(m['o'][s]), float(m['h'][s:e].max()), float(m['l'][s:e].min()), float(m['c'][e - 1])) for s, e in zip(idx, list(idx[1:]) + [len(m)])]
out = {}
for v in sys.argv[1:] or ('MAIN', 'LONG', 'M1'):
    d = H / 'native' / f'nw-US100.ftmo-{v}-all'
    if not (d / 'trades.json.gz').exists(): continue
    T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    st = [abs(float(a) - float(b)) for _, a, b in ENT.findall(gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'ignore'))]
    if len(st) == 2 * len(T): st = st[::2]
    assert len(st) == len(T), (v, len(st), len(T)); tr = []; costs = []
    for i, t in enumerate(T):
        side = 1 if t['side'] == 'Long' else -1; mv = side * (t['close_price'] - t['open_price'])
        ppl = t['gross_profit'] / (mv * t['volume']) if abs(mv) > 1e-9 and t['volume'] > 0 else None; unit = st[i] * t['volume'] * ppl if ppl else None
        tr.append(dict(open_epoch=ep(t['open_time']), side=side, stop=st[i], target=st[i], hold_seconds=ep(t['close_time']) - ep(t['open_time']), r=t['net_profit'] / unit if unit else mv / st[i]))
        if unit: costs.append(abs(t['total_costs']) / unit)
    rc = robustness.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=float(np.mean(costs)) if costs else 0.0)
    out[f'US100.ftmo-{v}'] = {a: b for a, b in rc.items() if a not in ('copies_totals', 'totals')}; print(v, json.dumps(out[f'US100.ftmo-{v}'])[-260:], flush=True)
old = json.loads((H / 'CONTROLS.json').read_text()) if (H / 'CONTROLS.json').exists() else {}
old.update(out); (H / 'CONTROLS.json').write_text(json.dumps(old, indent=1), encoding='utf-8')
