"""2026 real-tick delay check: same days, trade by trade. F26 = real ticks 150 ms, G26 = real ticks random delay (reel), H26 = real ticks no delay, A = our usual (1-min bars, 150 ms) sliced to 2026.
R = (gross + commission + swap - extra custom-symbol commission) / initial stop money. -> COMPARE26.json"""
import importlib.util, json, statistics
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
s2 = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s2); s2.loader.exec_module(BD); BD.H = H
X = {'A_M1_EXM1': 0.625}; T0 = datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp()
def trades(k):
    P = BD.positions(k); v = [BD.ppl(p) for p in P]; med = statistics.median([x for x in v if x and x > 0]); out = {}
    for p, x in zip(P, v):
        if p['sl'] <= 0 or p['op'] < T0: continue
        x = x if x and x > 0 and abs(x / med - 1) < 0.5 else med
        out[datetime.fromtimestamp(p['op'], timezone.utc).date().isoformat()] = dict(r=(p['gross'] + p['com'] + p['swap'] - X.get(k, 0) * 2 * p['vol']) / (abs(p['fill'] - p['sl']) * x * p['vol']), fill=p['fill'], side=p['side'])
    return out
T = {k: trades(k) for k in ('A_M1_EXM1', 'F26_M4_150', 'G26_M4_RAND', 'H26_M4_0MS') if (H / 'native' / k).exists()}
def st(d):
    r = np.array([v['r'] for v in d.values()]); return dict(trades=len(r), R=round(float(r.sum()), 1), PF=round(float(r[r > 0].sum() / -r[r < 0].sum()), 2), win=round(float((r > 0).mean() * 100), 1), avg_R=round(float(r.mean()), 3))
out = {k: st(v) for k, v in T.items()}
common = sorted(set.intersection(*[set(v) for v in T.values()]))
out['same_days'] = dict(days=len(common), **{k: round(sum(T[k][d]['r'] for d in common), 2) for k in T})
if 'F26_M4_150' in T and 'G26_M4_RAND' in T:
    df = [abs(T['G26_M4_RAND'][d]['fill'] - T['F26_M4_150'][d]['fill']) for d in common]
    out['fill_diff_points_rand_vs_150'] = dict(mean=round(float(np.mean(df)), 2), max=round(float(np.max(df)), 2), identical=sum(x < 1e-6 for x in df))
for k, v in out.items(): print(k, v)
(H / 'COMPARE26.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
