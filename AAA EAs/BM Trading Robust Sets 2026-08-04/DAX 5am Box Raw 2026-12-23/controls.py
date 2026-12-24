"""Random-entry control (robustness.random_entry_control, 200 copies: same side / clock time / initial stop / holding time on random days, price only on both sides) for MAIN,
plus price-only buy & hold from the read-only DE30 M1 export (the benchmark EA refuses EUR-priced symbols)."""
import gzip, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); import robustness  # noqa: E402
ep = lambda s: int(datetime.fromisoformat(s[:19]).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
m = np.load(H.parent / 'DE40 Turnaround Tuesday Raw 2026-12-21/bars/DE30_m1.npy'); bars = [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4])) for r in m]
d = H / 'native/nw-DE30.exm1-MAIN-all'; T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
J = [float(a) for a in re.findall(r'DAXBOX (?:BUY|SELL) .*? dist ([\d.]+)', gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'))]
J = J[:len(J) // 2] if len(J) == 2 * len(T) else J; assert len(J) == len(T), (len(J), len(T))
tr = [dict(open_epoch=ep(t['open_time']), side=1 if t['side'] == 'Long' else -1, stop=s, target=None, hold_seconds=ep(t['close_time']) - ep(t['open_time']),
           r=(t['close_price'] - t['open_price']) * (1 if t['side'] == 'Long' else -1) / s) for t, s in zip(T, J)]
rc = robustness.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=0.0)
out = dict(MAIN={k: v for k, v in rc.items() if k not in ('copies_totals', 'totals')}); print(json.dumps(out['MAIN'])[-500:])
def bh(a, b):
    x = m[(m[:, 0] >= ep(a)) & (m[:, 0] < ep(b))][:, 4]; pk = np.maximum.accumulate(x)
    return dict(return_pct=round(100 * (x[-1] / x[0] - 1), 2), max_dd_pct=round(100 * float(np.max(1 - x / pk)), 2))
W = {'all': ('2020-01-01', '2026-12-19'), 'dev': ('2020-01-01', '2023-12-19'), 'val': ('2023-12-19', '2024-12-19'), 'oos': ('2024-12-19', '2026-12-19'), 'last12m': ('2025-12-19', '2026-12-19')}
out['buy_hold_price_only'] = {k: bh(*v) for k, v in W.items()}; print('BUY_HOLD', out['buy_hold_price_only'])
(H / 'CONTROLS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
