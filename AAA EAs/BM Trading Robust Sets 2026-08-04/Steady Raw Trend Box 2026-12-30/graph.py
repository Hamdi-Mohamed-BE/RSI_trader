import json
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; R = json.loads((H / 'RESULTS.json').read_text()); S = R['sims']; L = R['lanes']; C = {'Current Steady (B2)': '#1f5fa8', 'Steady with raw trend box': '#d9822b'}
fig, axs = plt.subplots(1, 3, figsize=(19, 6.2), gridspec_kw=dict(width_ratios=[1.2, 1.3, 1.0]))
ax = axs[0]
for v, col in C.items():
    d = np.array([r.get('pass_days', 10 ** 6) if r['ch'] == 'passed' else 10 ** 6 for r in S[v]['per_start']]); x = np.arange(1, 181); h = S[v]['history']['all starts']
    ax.plot(x, [100 * (d <= k).mean() for k in x], color=col, lw=2.3, label=f"{v}: 30 d {h['pass_30']}%, 180 d {h['pass_180']}%, lost {h['lost']}%")
ax.set_title('Challenge passed by day (FTMO 1-Step $100k, 1,030 starts 2022-25)', fontsize=10.5); ax.set_ylim(0, 100); ax.grid(alpha=.25); ax.legend(fontsize=8.5, frameon=False, loc='lower right'); ax.set_xlabel('days')
ax = axs[1]; labs = ['pass <=60 d', 'pass <=180 d', 'challenge lost', 'funded lost 12 m']; x = np.arange(4); w = .38
for i, (v, col) in enumerate(C.items()):
    h = S[v]['history']['all starts']; vals = [h['pass_60'], h['pass_180'], h['lost'], h['funded_lost_12m_pct']]
    ax.bar(x + (i - .5) * w, vals, w - .03, color=col, label=v)
    for xx, vv in zip(x + (i - .5) * w, vals): ax.text(xx, vv + 1, f'{vv:g}', ha='center', fontsize=8.5)
ax.set_xticks(x, labs); ax.set_ylim(0, 110); ax.grid(axis='y', alpha=.25); ax.legend(fontsize=9, frameon=False)
h1, h2 = (S[v]['history']['all starts'] for v in C)
ax.set_title(f"Funded 3 y median: ${h1['total_3y_median']/1000:,.0f}k vs ${h2['total_3y_median']/1000:,.0f}k;  per month alive ${h1['per_month_alive_median']:,.0f} vs ${h2['per_month_alive_median']:,.0f}", fontsize=10.5)
ax = axs[2]; yrs = ['2022', '2023', '2024', '2025', '2026']; x = np.arange(5)
for i, (k, col, lab) in enumerate((('B2 control', '#1f5fa8', 'NQ Box B2'), ('raw trend', '#d9822b', 'raw trend box'))):
    v = [L[k]['years'].get(y, 0) for y in yrs]; ax.bar(x + (i - .5) * w, v, w - .03, color=col, label=f"{lab}: {L[k]['trades']} tr, {L[k]['R']:+.1f}R, PF {L[k]['PF']}, win {L[k]['win']}%")
    for xx, vv in zip(x + (i - .5) * w, v): ax.text(xx, vv + (1 if vv >= 0 else -4), f'{vv:+.0f}', ha='center', fontsize=8)
ax.axhline(0, color='#555', lw=.8); ax.set_xticks(x, yrs); ax.set_ylabel('R per year'); ax.grid(axis='y', alpha=.25); ax.legend(fontsize=8.3, frameon=False, loc='upper right')
ax.set_title('The NQ lane alone, FTMO prices, R per year', fontsize=10.5)
fig.suptitle('Steady: current build (NQ Box B2) vs NQ Box B2 replaced by the raw trend box - FTMO prices + swaps, installed guard, 0.5%', fontsize=12.5)
fig.tight_layout(); fig.savefig(H / 'SWAP.png', dpi=100)
for v in C: print(v, S[v]['paths'])
