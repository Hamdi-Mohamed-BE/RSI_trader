"""Pipeline random-entry control for the Conti ORB long (robustness.random_entry_control: 200 copies, same side / clock time / stop / target / hold on random days, p <= 0.10).
Price-only on both sides (spread / swap excluded from real trades and copies). Bars: read-only USTEC M1 export `Best 1-Step Since 2019 2026-12-15/bars/USTEC_m1.npy` (ends 2026-12-14)."""
import gzip, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); import robustness  # noqa: E402
ep = lambda s: int(datetime.fromisoformat(s[:19]).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
m = np.load(H.parent / 'Best 1-Step Since 2019 2026-12-15' / 'bars' / 'USTEC_m1.npy')
bars = [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4])) for r in m]; END = bars[-1][0]
out = {}
for v, tgt in (('CONTI_MAIN', 1.0), ('CONTI_OPT', 0.75)):
    d = H / 'native' / f'nw-USTEC-{v}-all'
    if not (d / 'trades.json.gz').exists(): continue
    T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    J = [(float(a), float(b)) for a, b in re.findall(r'CONTI_ENTRY e=([\d.]+) sl=([\d.]+)', gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'))]
    J = J[:len(J) // 2] if len(J) == 2 * len(T) else J
    assert len(J) == len(T), (v, len(J), len(T))
    tr = []
    for t, (e, sl) in zip(T, J):
        if ep(t['open_time']) >= END - 86400: continue
        stop = abs(e - sl); side = 1 if t['side'].lower().startswith('b') else -1
        tr.append(dict(open_epoch=ep(t['open_time']), side=side, stop=stop, target=tgt * stop, hold_seconds=ep(t['close_time']) - ep(t['open_time']), r=(t['close_price'] - t['open_price']) * side / stop))
    rc = robustness.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=0.0)
    out[v] = {k: x for k, x in rc.items() if k not in ('copies_totals', 'totals')}; print(v, json.dumps(out[v])[-400:], flush=True)
(H / 'CONTROLS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
