import json
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; D = json.loads((H / 'DAILY.json').read_text()); T = ['13 (Live Profile)', '14 (+ USDJPY Breakout Daily)']; C = ['#1f5fa8', '#d9822b']
fig, axs = plt.subplots(1, 3, figsize=(20, 6))
ax = axs[0]; yrs = [str(y) for y in range(2017, 2027)]; x = np.arange(len(yrs)); w = .4
for i, t in enumerate(T):
    v = [D['since_2017_exness'][t]['years'].get(y, 0) for y in yrs]; s = D['since_2017_exness'][t]
    ax.bar(x + (i - .5) * w, v, w - .02, color=C[i], label=f"{t}: {s['R']:+.0f}R, PF {s['PF']}, max DD {s['maxDD_R']}R, {s['per_month']} trades/mo")
ax.set_xticks(x, yrs); ax.set_ylabel('R per year'); ax.grid(axis='y', alpha=.25); ax.legend(fontsize=8.5, frameon=False, loc='upper left'); ax.set_title('Exness prices since 2017 (Nasdaq / DAX EAs from Jul 2019)', fontsize=10.5)
ax = axs[1]; labs = ['from 2024 DDL\nend ($k)', 'MC 3y median\nend ($k)', 'MC 3y STRESS\nmedian end ($k)']; x = np.arange(3)
for i, t in enumerate(T):
    o = D[t]; v = [o['history']['from_2024 DDL']['final'] / 1e3, o['mc']['w156 BASE']['DDL']['final_median'] / 1e3, o['mc']['w156 STRESS']['DDL']['final_median'] / 1e3]
    ax.bar(x + (i - .5) * w, v, w - .02, color=C[i], label=t)
    for xx, vv in zip(x + (i - .5) * w, v): ax.text(xx, vv * 1.02, f'{vv:,.0f}', ha='center', fontsize=8.5)
ax.set_xticks(x, labs); ax.legend(fontsize=9, frameon=False); ax.grid(axis='y', alpha=.25); ax.set_title('$10k at the installed 1-3% ladder', fontsize=10.5)
ax = axs[2]; labs = ['from 2024\nmax DD %', 'MC 3y\nDD p95 %', 'MC STRESS\nDD p95 %', 'MC STRESS\nworst DD %']
for i, t in enumerate(T):
    o = D[t]; v = [100 * o['history']['from_2024 DDL']['max_eq_dd'], 100 * o['mc']['w156 BASE']['DDL']['dd_p95'], 100 * o['mc']['w156 STRESS']['DDL']['dd_p95'], 100 * o['mc']['w156 STRESS']['DDL']['dd_worst']]
    xx = np.arange(4) + (i - .5) * w; ax.bar(xx, v, w - .02, color=C[i], label=t)
    for a, b in zip(xx, v): ax.text(a, b + 1, f'{b:.0f}', ha='center', fontsize=8.5)
ax.set_xticks(np.arange(4), labs); ax.legend(fontsize=9, frameon=False); ax.grid(axis='y', alpha=.25); ax.set_title('Drawdown (equity, incl. open trades)', fontsize=10.5)
fig.suptitle('Live Profile: 13 EAs vs + USDJPY Breakout Daily (the NYC + Daily "mixed" pair) - Exness prices', fontsize=12.5); fig.tight_layout(); fig.savefig(H / 'graphs' / 'DAILY_ADDED.png', dpi=95)
