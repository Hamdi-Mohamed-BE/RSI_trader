"""Pipeline random-entry control (robustness.random_entry_control: 200 copies, same side / clock time / stop / target / holding time on random
days, p <= 0.10) for every non-random version. Stop / target distances from the EA's RS_ENTRY journal lines; real R = net / 1% of balance at entry;
copies on M5 bars built from the read-only M1 export in `Index IBS Frequency Raw 2026-12-03/bars/`, charged the real average commission + swap."""
import gzip, importlib.util, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); import robustness  # noqa: E402
s = importlib.util.spec_from_file_location('st', H / 'study.py'); st = importlib.util.module_from_spec(s); s.loader.exec_module(st)
ep = lambda x: int(datetime.fromisoformat(x).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
ENT = re.compile(r'(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)\s+RS_ENTRY (buy|sell) e=([\d.]+) sl=([\d.]+) tp=([\d.]+)')
m = np.load(H.parent / 'Index IBS Frequency Raw 2026-12-03' / 'bars' / 'USTEC_m1.npy'); k = (m[:, 0] // 300).astype(np.int64)
idx = np.flatnonzero(np.r_[True, k[1:] != k[:-1]]); bars = [(int(k[a] * 300), float(m[a, 1]), float(m[a:b, 2].max()), float(m[a:b, 3].min()), float(m[b - 1, 4])) for a, b in zip(idx, list(idx[1:]) + [len(m)])]
out = {}
for v in [x for x in st.CASES['USTEC'] if not x.startswith('RAND')]:
    d = H / 'native' / f'nw-USTEC-{v}-all'
    if not (d / 'trades.json.gz').exists(): continue
    T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    E = [x[1:] for x in dict((x[0], x) for x in ENT.findall(gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'))).values()]; assert len(E) == len(T), (v, len(E), len(T))
    bal = float(st.DEP); tr = []; costs = []
    for t, (sd, e, sl, tp) in zip(T, E):
        u = 0.01 * bal; bal += t['net_profit']
        tr.append(dict(open_epoch=ep(t['open_time']), side=1 if t['side'] == 'Long' else -1, stop=abs(float(e) - float(sl)), target=abs(float(tp) - float(e)),
                       hold_seconds=ep(t['close_time']) - ep(t['open_time']), r=t['net_profit'] / u)); costs.append(abs(t['total_costs']) / u)
    rc = robustness.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=float(np.mean(costs)))
    out[f'USTEC-{v}'] = {a: b for a, b in rc.items() if a not in ('copies_totals', 'totals')}; print(v, json.dumps(out[f'USTEC-{v}'])[-260:], flush=True)
(H / 'CONTROLS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
