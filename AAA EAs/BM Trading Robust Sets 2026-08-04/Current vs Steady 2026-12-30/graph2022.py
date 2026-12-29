import json
from collections import defaultdict
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; b = json.loads((H / 'BLOCKED2026_2022.json').read_text()); w = json.loads((H / 'WHATIF2026_2022.json').read_text())
pe = b['per_ea']; ks = list(pe)
fig, axs = plt.subplots(1, 3, figsize=(23, 7.5), gridspec_kw=dict(width_ratios=[1.6, 1, 1]))
ax = axs[0]; x = np.arange(len(ks)); v = [pe[k]['R'] for k in ks]
ax.barh(x, v, color=['#2e7d4f' if a > 0 else '#c0392b' for a in v])
for xi, k in zip(x, ks):
    p = pe[k]; ax.text(max(p['R'], 0) + 1, xi, f"{p['blocked']} blocked ({p['wins']} would win / {p['losses']} lose): {p['R']:+.1f}R  (${p['usd']:,}) | {p['shrunk']} shrunk, {p['shrunk_R_lost']:+.1f}R lost", va='center', fontsize=8)
ax.set_yticks(x, ks, fontsize=9); ax.invert_yaxis(); ax.axvline(0, color='black', lw=.6); ax.grid(axis='x', alpha=.25); ax.set_xlim(min(v) - 5, max(v) * 2.1)
ax.set_title(f"Steady guard 2022-01-03 -> 2026-12-15: {b['total']['blocked']:,} blocked signals = {b['total']['R']:+.1f}R if taken (+ {b['total']['shrunk']} shrunk)\n98.6% blocked for 'no room left' (2.5% open-risk cap / daily reserve / symbol cap)", fontsize=10.5)
ax = axs[1]; y = defaultdict(lambda: [0, 0.0])
for r in b['rows']: y[r['year']][0] += 1; y[r['year']][1] += r['R']
ys = sorted(y); ax.bar(ys, [y[k][1] for k in ys], color='#2e7d4f')
for k in ys: ax.text(k, y[k][1] + 1, f"{y[k][0]} blocked\n{y[k][1]:+.1f}R", ha='center', fontsize=9)
ax.set_title('Blocked signals per year (their R if taken)', fontsize=10.5); ax.grid(axis='y', alpha=.25); ax.set_ylabel('R')
ax = axs[2]; labs = ['installed guard', 'guard without\nroom caps', 'no guard']; ks2 = list(w)
nets = [w[k]['net'] / 1000 for k in ks2]; lost = [sum(1 for e in w[k]['events'] if e.startswith('funded') and 'breach' in e) for k in ks2]
ax.bar(range(3), nets, color=['#1f5fa8', '#d9822b', '#9aa4b2'])
for i in range(3): ax.text(i, nets[i] + 5, f"${nets[i]:,.0f}k net\n{w[ks2[i]]['challenges']} challenges\n{lost[i]} funded accounts lost", ha='center', fontsize=9.5)
ax.set_xticks(range(3), labs); ax.set_ylim(0, max(nets) * 1.25); ax.set_ylabel('$k (payouts - fees)'); ax.grid(axis='y', alpha=.25)
ax.set_title('One FTMO 1-Step $100k account from 2022-01-03\n(new challenge after any loss, payout every 30 d)', fontsize=10.5)
fig.suptitle('Steady: what the guard blocked since 2022, per EA, and what taking those trades would have done (FTMO prices, in-sample)', fontsize=13)
fig.tight_layout(rect=(0, 0, 1, .94)); fig.savefig(H / 'BLOCKED_2022.png', dpi=90)
