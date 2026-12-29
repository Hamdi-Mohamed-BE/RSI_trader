"""Native MT5 run of the STAGE B PICK (REF 14:00, entry 02:00, exit 14:00 NY, follow, 1.5% stop, trail 1 daily ATR from +0.5R) with the raw EA (InpTrailR added, default 0).
Runs: XAUUSD.ftm2 2020 -> latest and XAUUSD.d21 for 2021 (as the raw test). -> native/ + NATIVE_PICK.json"""
import gzip, importlib.util, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; R = H.parent.parent / 'Gold NightFollow Raw 2026-12-28'
s = importlib.util.spec_from_file_location('gn', R / 'gn.py'); G = importlib.util.module_from_spec(s); s.loader.exec_module(G)
G.H = H; G.EX5 = R / 'EA/Gold NightFollow Research EA.ex5'; G.INP = dict(InpRefMin='840', InpEntryMin='120', InpStopPct='1.5', InpLots='0.1', InpTrailR='0', InpTrailATR='1.0', InpTrailStartR='0.5')
if sys.argv[1] == 'run': G.run()
else:
    N = H / 'native'; T = [t for t in json.loads(gzip.open(N / 'nw-XAUUSD.ftm2-MAIN-all/trades.json.gz').read()) if not t['open_time'].startswith('2021')]
    T += json.loads(gzip.open(N / 'nw-XAUUSD.d21-MAIN-all/trades.json.gz').read()); T.sort(key=lambda t: t['open_time'])
    r = np.array([(t['net_profit'] - 6 * t['volume']) / (0.015 * t['open_price'] * 100 * t['volume']) for t in T]); y = np.array([int(t['open_time'][:4]) for t in T]); op = [t['open_time'][:10] for t in T]
    def st(m):
        x = r[m]; e = np.cumsum(x); dd = float(np.max(np.maximum.accumulate(np.r_[0, e]) - np.r_[0, e])); return dict(trades=int(len(x)), R=round(float(x.sum()), 2), PF=round(float(x[x > 0].sum() / -x[x < 0].sum()), 3), DD=round(dd, 2), win=round(100 * float((x > 0).mean()), 1))
    o = np.array(op); out = dict(all=st(np.ones(len(r), bool)), dev=st(o < '2023-12-29'), val=st((o >= '2023-12-29') & (o < '2024-12-29')), oos=st(o >= '2024-12-29'), years={int(k): st(y == k) for k in range(2020, 2027)})
    sel = json.loads((H / 'GRAPH.json').read_text()) if (H / 'GRAPH.json').exists() else {}
    (H / 'NATIVE_PICK.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
