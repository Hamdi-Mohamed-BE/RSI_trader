"""Compare the three tester-setting runs (run.py). R = (gross + commission + swap - extra custom-symbol commission) / initial stop money. -> RESULTS.json, CHECK.png"""
import importlib.util, json, statistics
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
s2 = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s2); s2.loader.exec_module(BD); BD.H = H
RUNS = {'A_M1_EXM1': 'Our usual: 1-min bars (USTEC.exm1), 150 ms', 'B_M4_150': 'Real ticks on broker USTEC, 150 ms (distorted: holiday session table)', 'D_M1_RAND': '1-min bars (USTEC.exm1), random delay (reel)', 'E_M1_0MS': '1-min bars (USTEC.exm1), no delay'}
EXTRA_COM = {'A_M1_EXM1': 0.625, 'D_M1_RAND': 0.625, 'E_M1_0MS': 0.625}
ep = lambda d: datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()  # noqa: E731
A0, A1 = ep('2020-01-01'), ep('2026-12-19'); SPLIT = A0 + 0.75 * (A1 - A0)
out = {'forward_split': datetime.fromtimestamp(SPLIT, timezone.utc).date().isoformat()}
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(12, 5.5))
for k, label in RUNS.items():
    if not (H / 'native' / k).exists(): continue
    P = BD.positions(k); v = [BD.ppl(p) for p in P]; med = statistics.median([x for x in v if x and x > 0]); L = []
    for p, x in zip(P, v):
        if p['sl'] <= 0: continue
        x = x if x and x > 0 and abs(x / med - 1) < 0.5 else med
        L.append((p['op'], (p['gross'] + p['com'] + p['swap'] - EXTRA_COM.get(k, 0) * 2 * p['vol']) / (abs(p['fill'] - p['sl']) * x * p['vol']), p['gross'] + p['com'] + p['swap']))
    L.sort()
    def st(a, b):
        x = [q for q in L if a <= q[0] < b]; r = np.array([q[1] for q in x]); eq = np.cumsum(r); mo = (b - a) / 86400 / 30.4375
        return dict(trades=len(r), per_month=round(len(r) / mo, 1), per_day=round(len(r) / mo / 21.74, 2), R=round(float(r.sum()), 1), PF=round(float(r[r > 0].sum() / -r[r < 0].sum()), 2),
                    win=round(float((r > 0).mean() * 100), 1), avg_R=round(float(r.mean()), 3), dd_R=round(float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()), 1))
    meta = json.loads((H / 'native' / k / 'run.json').read_text()) if (H / 'native' / k / 'run.json').exists() else {}
    wd = Counter(datetime.fromtimestamp(q[0], timezone.utc).strftime('%a') for q in L)
    out[k] = dict(label=label, all=st(A0, A1), first_3q=st(A0, SPLIT), last_q=st(SPLIT, A1), weekdays=dict(wd), report={a: meta.get(a) for a in ('net_profit', 'profit_factor', 'max_drawdown_pct', 'trades', 'flags')},
                  years={str(y): st(ep(f'{y}-01-01'), ep(f'{y + 1}-01-01') if y < 2026 else A1)['R'] for y in range(2020, 2027)})
    print(k, out[k]['all'], '| first 3/4', out[k]['first_3q']['R'], 'last 1/4', out[k]['last_q']['R'], '|', dict(wd), flush=True)
    ax.plot([datetime.fromtimestamp(q[0], timezone.utc) for q in L], np.cumsum([q[1] for q in L]), lw=1.8, label=f"{label}: {out[k]['all']['R']:+.1f}R, PF {out[k]['all']['PF']}")
ax.axvline(datetime.fromtimestamp(SPLIT, timezone.utc), color='#999', ls='--', lw=1); ax.text(datetime.fromtimestamp(SPLIT, timezone.utc), ax.get_ylim()[1] * 0.95, '  last 1/4 ("forward")', color='#666', fontsize=9)
ax.set_ylabel('Cumulative R'); ax.grid(alpha=.25); ax.legend(frameon=False, loc='upper left')
ax.set_title('Nasdaq 5M (installed: EMA120 trail, skip, DI ON), 2020-01-01 -> 2026-12-19, same EA and inputs - only the MT5 tester settings change', loc='left', fontsize=10.5)
fig.tight_layout(); fig.savefig(H / 'CHECK.png', dpi=115)
(H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
