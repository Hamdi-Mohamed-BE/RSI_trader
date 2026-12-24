"""MT5 (USTEC.dkm1, Model 1) vs Python engine, per version: trades, R, PF, per year, same-day/side match. python compare_native.py -> NATIVE_COMPARE.json"""
import gzip, json, re
from collections import defaultdict
from datetime import datetime, date
import numpy as np
import search as S
Z = np.load(S.H / 'ledgers.npz'); LED = {tuple(k): r for k, r in zip(Z['keys'], Z['R'])}; SR = json.loads((S.H / 'SEARCH.json').read_text())
rawB = S.RAW.copy(); rawB[12] = 1
CF = {'RAW_A': S.RAW, 'RAW_B': rawB, 'A1': np.array(SR['A']['finalists'][0]['cfg']), 'B2': np.array(SR['B']['finalists'][1]['cfg'])}
W = dict(all=(date(2020, 1, 1), date(2026, 12, 19)), dev=(date(2020, 1, 1), date(2023, 12, 19)), val=(date(2023, 12, 19), date(2024, 12, 19)), oos=(date(2024, 12, 19), date(2026, 12, 19)))
W.update({str(y): (date(y, 1, 1), date(y + 1, 1, 1) if y < 2026 else date(2026, 12, 19)) for y in range(2020, 2027)})


def st(x, months):
    x = np.array(x); eq = np.cumsum(x); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()) if len(x) else 0
    pos, neg = x[x > 0].sum(), -x[x < 0].sum()
    return dict(trades=len(x), per_month=round(len(x) / months, 2), per_day=round(len(x) / (months * 21.74), 2), R=round(float(x.sum()), 1), pct=round(float(x.sum()), 1),
                PF=round(float(pos / neg), 2) if neg else None, win=round(100 * float((x > 0).mean()), 1) if len(x) else 0, dd_R=round(dd, 1))


out = {}
for k, c in CF.items():
    T = json.loads(gzip.open(S.H / f'native-dkm1/nw-USTEC.dkm1-{k}-all/trades.json.gz').read())
    nat = defaultdict(list)
    for t in T:
        d = datetime.fromisoformat(t['open_time'].replace('.', '-', 2)).date(); nat[d].append((1 if t['side'] == 'Long' else -1, t['net_profit'] / 100.0, t.get('commission', 0), t.get('swap', 0)))
    R = LED[tuple(float(x) for x in c)]; py = {}
    for i, d in enumerate(S.DAYS):
        v = R[i][~np.isnan(R[i])]
        if len(v): py[d] = float(v.sum())
    res = {}
    for w, (a, b) in W.items():
        m = (b - a).days / 30.4375
        res[w] = dict(mt5=st([r for d in sorted(nat) if a <= d < b for _, r, _, _ in nat[d]], m), python=st([py[d] for d in sorted(py) if a <= d < b], m))
    both = set(nat) & set(py); diff = [sum(r for _, r, _, _ in nat[d]) - py[d] for d in both]
    res['match'] = dict(mt5_days=len(nat), python_days=len(py), same_days=len(both), only_mt5=len(set(nat) - set(py)), only_python=len(set(py) - set(nat)),
                        mean_R_diff_same_days=round(float(np.mean(diff)), 3), median_abs_diff=round(float(np.median(np.abs(diff))), 3),
                        commission_total=round(sum(c for d in nat for _, _, c, _ in nat[d]), 2), swap_total=round(sum(s for d in nat for _, _, _, s in nat[d]), 2))
    out[k] = res
    print(k, 'MT5', res['all']['mt5'], '\n   PY ', res['all']['python'], '\n   match', res['match'])
(S.H / 'NATIVE_COMPARE.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
