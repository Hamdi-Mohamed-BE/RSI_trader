"""Random-entry control (robustness.random_entry_control, 200 copies, same NY entry time and holding time on random days, price only) for G10_MAIN on US30.exm1 / USTEC.exm1, and
price-only buy & hold (the benchmark EA's report check fails on custom symbols). Bars = read-only export (ExportIdxOHLC.mq5). Copy of the DE40 controls.py."""
import gzip, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); import robustness  # noqa: E402
ep = lambda s: int(datetime.fromisoformat(s[:19]).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
CF = Path.home() / 'AppData/Roaming/MetaQuotes/Terminal/Common/Files/CalyxDuka'; DT = np.dtype([('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8')])
W = {'all': ('2020-01-01', '2026-12-19'), 'dev': ('2020-01-01', '2023-12-19'), 'val': ('2023-12-19', '2024-12-19'), 'oos': ('2024-12-19', '2026-12-19'), 'last12m': ('2025-12-19', '2026-12-19')}
out = {}
for sym in ('US30.exm1', 'USTEC.exm1'):
    a = np.fromfile(CF / f'{sym}_ohlc.bin', dtype=DT); bars = list(zip(a['t'].tolist(), a['o'].tolist(), a['h'].tolist(), a['l'].tolist(), a['c'].tolist()))
    d = H / 'native' / f'nw-{sym}-G10_MAIN-all'; T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    J = [float(x) for x in re.findall(r'TT_ENTRY e=([\d.]+)', gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'))]
    J = J[:len(J) // 2] if len(J) == 2 * len(T) else J; assert len(J) == len(T), (sym, len(J), len(T))
    tr = [dict(open_epoch=ep(t['open_time']), side=1, stop=e * 10.0, target=None, hold_seconds=ep(t['close_time']) - ep(t['open_time']), r=(t['close_price'] - t['open_price']) / (e * 10.0)) for t, e in zip(T, J)]
    rc = robustness.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=0.0)
    m = a[(a['t'] >= ep('2019-07-01'))]
    def bh(x0, x1):
        x = m[(m['t'] >= ep(x0)) & (m['t'] < ep(x1))]['c']; pk = np.maximum.accumulate(x); return dict(return_pct=round(100 * (x[-1] / x[0] - 1), 2), max_dd_pct=round(100 * float(np.max(1 - x / pk)), 2))
    out[sym] = dict(random_entry={k: v for k, v in rc.items() if k not in ('copies_totals', 'totals')}, buy_hold_price_only={k: bh(*v) for k, v in W.items()})
    print(sym, json.dumps(out[sym]['random_entry'])[-300:], out[sym]['buy_hold_price_only'], flush=True)
(H / 'CONTROLS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
