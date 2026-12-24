"""R per trade = (gross + commission + swap) / (|fill - initial order SL| x $ per point per lot x lots), from the native report Deals / Orders (Best 1-Step 13 Since 2019 build.py
positions()); Exness commission per lot round trip added (custom symbols charge none): USTEC 0.625, US30 0.626, US500 0.250, DE30 0.623. -> RESULTS.json"""
import importlib.util, json, statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD); BD.H = H
COM = {'USTEC.exm1': 0.625, 'US30.exm1': 0.626, 'US500.exm1': 0.25, 'DE30.exm1': 0.623}
EAS = ['nasdaq-5m-candle-momentum', 'overnight-bias-orb', 'morning-momentum', 'nasdaq-efficiency-breakout', 'us100-selective-orb-v3']
W = dict(dev=('2020-01-01', '2023-12-19'), val=('2023-12-19', '2024-12-19'), oos=('2024-12-19', '2026-12-19'), last12m=('2025-12-19', '2026-12-19'), all=('2020-01-01', '2026-12-19'))
ep = lambda d: datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()  # noqa: E731


def rows(sym, ea):
    P = BD.positions(f'{sym}-{ea}'); v = [BD.ppl(p) for p in P]; med = statistics.median([x for x in v if x and x > 0]); out = []
    for p, x in zip(P, v):
        if p['sl'] <= 0: continue
        x = x if x and x > 0 and abs(x / med - 1) < 0.5 else med
        out.append((p['op'], max(e[0] for e in p['exits']), (p['gross'] + p['com'] + p['swap'] - COM[sym] * p['vol']) / (abs(p['fill'] - p['sl']) * x * p['vol'])))
    return out


def stats(r, a, b):
    x = [q for q in r if ep(a) <= q[0] < ep(b)]
    if not x: return dict(trades=0)
    v = np.array([q[2] for q in x]); eq = np.cumsum(v); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()); mo = (ep(b) - ep(a)) / 86400 / 30.4375
    days = defaultdict(float)
    for q in x: days[q[1] // 86400] += q[2]
    return dict(trades=len(x), per_month=round(len(x) / mo, 1), per_day=round(len(x) / mo / 21.74, 2), R=round(float(v.sum()), 1), PF=round(float(v[v > 0].sum() / -v[v < 0].sum()), 2) if (v < 0).any() else None,
                win=round(100 * float((v > 0).mean()), 1), dd=round(dd, 1), without_best5=round(float(v.sum()) - sum(sorted(days.values(), reverse=True)[:5]), 1))


out = {}
for sym in COM:
    for ea in EAS:
        if not (H / 'native' / f'{sym}-{ea}').exists(): continue
        r = rows(sym, ea); out[f'{sym}|{ea}'] = dict(windows={w: stats(r, *v) for w, v in W.items()}, years={str(y): stats(r, f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else '2026-12-19').get('R') for y in range(2020, 2027)})
        a = out[f'{sym}|{ea}']; x = a['windows']
        a['raw_screen'] = bool((x['all'].get('PF') or 0) >= 1.15 and x['dev'].get('R', 0) > 0 and x['val'].get('R', 0) > 0 and x['all'].get('without_best5', 0) > 0)
        print(f"{sym:11s} {ea:28s}", {w: (x[w].get('trades'), x[w].get('R'), x[w].get('PF')) for w in ('all', 'dev', 'val', 'oos', 'last12m')}, 'DD', x['all'].get('dd'), 'w/o5', x['all'].get('without_best5'), 'PASS' if a['raw_screen'] else '')
(H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
