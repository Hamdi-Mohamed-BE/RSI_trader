import json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; d = json.loads((H / 'P3_DETAIL.json').read_text()); S = json.loads((H / 'SIDE.json').read_text())['Steady']
P0 = d['paths']['P0 installed']; P3 = d['paths']['P3 close lower-ranked winners']; A3 = d['starts_P3']['all starts']; A0 = dict(S['challenge'], **S['funded'])
c0, c3 = '#1f5fa8', '#d9822b'
fig, axs = plt.subplots(3, 2, figsize=(22, 20))
def pair(ax, labels, a, b, title, fmt, la='P0 installed', lb='P3 close lower-ranked winners'):
    x = np.arange(len(labels)); ax.bar(x - .2, a, .38, color=c0, label=la); ax.bar(x + .2, b, .38, color=c3, label=lb)
    for xi, u, v in zip(x, a, b): ax.text(xi - .2, u, fmt(u), ha='center', va='bottom', fontsize=8.5); ax.text(xi + .2, v, fmt(v), ha='center', va='bottom', fontsize=8.5)
    ax.set_xticks(x, labels, fontsize=9); ax.set_title(title, fontsize=11); ax.legend(fontsize=9, frameon=False); ax.grid(axis='y', alpha=.25)
k = ['pass_30', 'pass_60', 'pass_90', 'pass_total', 'failed', 'lost_12m_pct']
pair(axs[0, 0], ['pass <=30 d', 'pass <=60 d', 'pass <=90 d', 'pass at all', 'challenge lost', 'funded lost <=12 m'], [A0[x] for x in k], [A3[x] for x in k],
     'FTMO 1-Step $100k, 1,030 weekday starts 2022-25 (%)', lambda v: f'{v:.1f}%')
pair(axs[0, 1], ['first payout (mean)', 'per month funded (mean)', '3-y total (mean, $00)', 'path 2022 net ($00)', 'path 2026 net ($00)'],
     [A0['first_payout_mean'], A0['per_month_mean'], A0['total_3y_mean'] / 100, P0['from2022']['net'] / 100, P0['from2026']['net'] / 100],
     [A3['first_payout_mean'], A3['per_month_mean'], A3['total_3y_mean'] / 100, P3['from2022']['net'] / 100, P3['from2026']['net'] / 100], 'Money ($; last three in $100s)', lambda v: f'{v:,.0f}')
ys = sorted(P0['from2022']['paid_per_year']); pair(axs[1, 0], ys, [P0['from2022']['paid_per_year'][y] / 1000 for y in ys], [P3['from2022']['paid_per_year'].get(y, 0) / 1000 for y in ys],
     f"One account from 2022-01-03: payouts per year ($k)  |  P0 {P0['from2022']['payouts']} payouts, 1 challenge  vs  P3 {P3['from2022']['payouts']} payouts, 1 challenge, {P3['from2022']['prio']['closes']} early closes", lambda v: f'{v:,.0f}')
ax = axs[1, 1]; pc = P3['from2022']['prio']['closed_by_ea']; ks = list(pc); x = np.arange(len(ks))
ax.barh(x - .2, [pc[e]['R_if_held'] for e in ks], .38, color='#9aa4b2', label='R if held to its own exit'); ax.barh(x + .2, [pc[e]['R_at_close'] for e in ks], .38, color=c3, label='R when closed early')
for xi, e in zip(x, ks): ax.text(max(pc[e]['R_if_held'], 0) + 2, xi, f"{pc[e]['closed']} closed, gave up {pc[e]['R_if_held'] - pc[e]['R_at_close']:+.1f}R", va='center', fontsize=8.5)
ne = P3['from2022']['prio']['new_entries_by_ea']; gain = sum(v['R'] for v in ne.values()); lost = sum(pc[e]['R_if_held'] - pc[e]['R_at_close'] for e in ks)
ax.set_yticks(x, ks, fontsize=9); ax.invert_yaxis(); ax.legend(fontsize=9, frameon=False, loc='lower right'); ax.grid(axis='x', alpha=.25)
ax.set_title(f"P3 2022 path: trades closed early to make room (in profit only)\n{P3['from2022']['prio']['new_trades_made_room']} new trades got room = {gain:+.1f}R; closing early gave up {lost:.1f}R", fontsize=11)
for j, (n, t) in enumerate((('from2022', 'Blocked signals, full run 2022-01-03 -> 2026-12-15'), ('from2026', 'Blocked signals, 2026 run'))):
    ax = axs[2, j]; b0 = P0[n]['blocked']; b3 = P3[n]['blocked']; ks = list(b0['per_ea']); x = np.arange(len(ks))
    ax.barh(x - .2, [b0['per_ea'][e]['blocked'] for e in ks], .38, color=c0, label=f"P0: {b0['total']} blocked = {b0['R']:+.1f}R (${b0['usd']:,}) if taken")
    ax.barh(x + .2, [b3['per_ea'].get(e, {}).get('blocked', 0) for e in ks], .38, color=c3, label=f"P3: {b3['total']} blocked = {b3['R']:+.1f}R (${b3['usd']:,}) if taken")
    for xi, e in zip(x, ks):
        u = b0['per_ea'][e]; v = b3['per_ea'].get(e, dict(blocked=0, R=0.0))
        ax.text(max(u['blocked'], v['blocked']) + 2, xi, f"P0 {u['blocked']} ({u['R']:+.1f}R)  |  P3 {v['blocked']} ({v['R']:+.1f}R)", va='center', fontsize=8.5)
    ax.set_yticks(x, ks, fontsize=9); ax.invert_yaxis(); ax.legend(fontsize=9, frameon=False, loc='lower right'); ax.grid(axis='x', alpha=.25); ax.set_title(t, fontsize=11)
    ax.set_xlim(0, max(b0['per_ea'][e]['blocked'] for e in ks) * 1.6)
fig.suptitle('Steady: P3 priority system (close lower-ranked WINNING trades to make room) vs installed guard - FTMO prices, in-sample simulation', fontsize=14)
fig.tight_layout(rect=(0, 0, 1, .965)); fig.savefig(H / 'P3_DETAIL.png', dpi=80)
