"""Installed Nasdaq 5M: REPLACE (carry 2, installed) vs SKIP while holding (carry 0, QuantLab). 1% compounding, $100k, native Model 1 USTEC.exm1. -> SKIP.json, SKIP.png"""
import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
src = (H / 'find_ql.py').read_text(encoding='utf-8').split('out = {}')[0]; G = {'__file__': str(H / 'find_ql.py'), '__name__': 'x'}; exec(src, G)
led = G['led']
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
W = [('dev 2019-07..2023-12', 0, datetime(2024, 1, 1).timestamp()), ('val 2024', datetime(2024, 1, 1).timestamp(), datetime(2025, 1, 1).timestamp()), ('2025-26', datetime(2025, 1, 1).timestamp(), 9e12)]
out = {}; fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 8), dpi=130)
for k, c, ls in (('DION_1PCT', '#2a6fdb', '-'), ('DION_SKIP', '#2a6fdb', '--'), ('DIOFF_1PCT', '#e67e22', '-'), ('DIOFF_SKIP', '#e67e22', '--')):
    L = led(k); R = np.array([x['R'] for x in L]); t = np.array([x['t'] for x in L])
    b = 100000 * np.cumprod(1 + 0.01 * R); pk = np.maximum.accumulate(np.r_[100000, b])[1:]; e = np.cumsum(R)
    ddr = float((np.maximum.accumulate(np.r_[0, e])[1:] - e).max()); months = (t[-1] - t[0]) / 86400 / 30.44
    o = dict(trades=len(R), per_month=round(len(R) / months, 1), per_day=round(len(R) / (months * 21.7), 2), R=round(float(R.sum()), 1), R_per_trade=round(float(R.mean()), 3),
             win=round(float((R > 0).mean() * 100), 1), PF=round(float(R[R > 0].sum() / -R[R < 0].sum()), 2), ret_pct=round((b[-1] / 1e5 - 1) * 100, 1), closed_dd_pct=round(float((1 - b / pk).max() * 100), 1),
             dd_R=round(ddr, 1), R_per_DD=round(float(R.sum()) / ddr, 2))
    o['windows'] = {n: round(float(R[(t >= a) & (t < z)].sum()), 1) for n, a, z in W}
    o['years'] = {}
    for y in range(2019, 2027):
        m = np.array([datetime.fromtimestamp(x, timezone.utc).year == y for x in t]); o['years'][y] = dict(trades=int(m.sum()), R=round(float(R[m].sum()), 1))
    out[k] = o; print(k, json.dumps(o))
    td = [datetime.fromtimestamp(x, timezone.utc) for x in t]
    lab = ('DI ON' if 'DION' in k else 'DI OFF') + (' SKIP' if 'SKIP' in k else ' REPLACE (installed)')
    a1.plot(td, e, color=c, ls=ls, lw=1.7, label=f'{lab}: {o["R"]:+.0f}R, {o["trades"]} trades, PF {o["PF"]}')
    a2.plot(td, (b / 1e5 - 1) * 100, color=c, ls=ls, lw=1.7, label=f'{lab}: {o["ret_pct"]:+.0f}%, closed DD {o["closed_dd_pct"]}%')
a1.set_title('Installed Nasdaq 5M (EMA120 trail): close old trade + take new signal (REPLACE) vs skip while holding (SKIP)', fontsize=11)
a1.set_ylabel('Cumulative R'); a2.set_ylabel('Return % at 1% risk (compounding)')
for a in (a1, a2): a.grid(alpha=0.25); a.legend(loc='upper left', fontsize=9, frameon=False); a.xaxis.set_major_locator(md.YearLocator()); a.xaxis.set_major_formatter(md.DateFormatter('%Y'))
fig.tight_layout(); fig.savefig(H / 'SKIP.png'); (H / 'SKIP.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
