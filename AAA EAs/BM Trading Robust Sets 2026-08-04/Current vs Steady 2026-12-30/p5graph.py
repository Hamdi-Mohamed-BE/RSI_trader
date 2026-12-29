import json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; d3 = json.loads((H / 'P3_DETAIL.json').read_text()); d4 = json.loads((H / 'P4_DETAIL.json').read_text()); d5 = json.loads((H / 'P5_DETAIL.json').read_text()); S = json.loads((H / 'SIDE.json').read_text())['Steady']
A = [dict(S['challenge'], **S['funded']), d3['starts_P3']['all starts'], d4['starts_P4']['all starts'], d5['starts_P5']['all starts']]
Pp = [d3['paths']['P0 installed'], d3['paths']['P3 close lower-ranked winners'], d4['paths']['P4 close lower-ranked winners > 1R'], d5['paths']['P5 close lower-ranked winners > 0.5R']]
names = ['P0 installed', 'P3 close any lower-ranked winner', 'P4 close lower-ranked only if >= +1R', 'P5 close lower-ranked only if >= +0.5R']; cols = ['#1f5fa8', '#d9822b', '#2e7d4f', '#7b3fa0']
fig, axs = plt.subplots(3, 2, figsize=(22, 19))
def tri(ax, labels, vals, title, fmt):
    x = np.arange(len(labels))
    for i in range(4):
        ax.bar(x + (i - 1.5) * .2, vals[i], .19, color=cols[i], label=names[i])
        for xi, v in zip(x, vals[i]): ax.text(xi + (i - 1.5) * .2, v, fmt(v), ha='center', va='bottom', fontsize=7)
    ax.set_xticks(x, labels, fontsize=9); ax.set_title(title, fontsize=11); ax.legend(fontsize=9, frameon=False); ax.grid(axis='y', alpha=.25)
k = ['pass_30', 'pass_60', 'pass_90', 'pass_total', 'failed', 'lost_12m_pct']
tri(axs[0, 0], ['pass <=30 d', 'pass <=60 d', 'pass <=90 d', 'pass at all', 'challenge lost', 'funded lost <=12 m'], [[a[x] for x in k] for a in A], 'FTMO 1-Step $100k, 1,030 weekday starts 2022-25 (%)', lambda v: f'{v:.1f}')
tri(axs[0, 1], ['days to pass (mean)', 'first payout ($00)', 'per month funded ($00)', '3-y total mean ($k)', 'path 2022 net ($k)', 'path 2026 net ($k)'],
    [[a['days_mean'], a['first_payout_mean'] / 100, a['per_month_mean'] / 100, a['total_3y_mean'] / 1000, p['from2022']['net'] / 1000, p['from2026']['net'] / 1000] for a, p in zip(A, Pp)], 'Days and money', lambda v: f'{v:,.0f}')
ys = sorted(Pp[0]['from2022']['paid_per_year'])
tri(axs[1, 0], ys, [[p['from2022']['paid_per_year'].get(y, 0) / 1000 for y in ys] for p in Pp], 'One account from 2022-01-03: payouts per year ($k), none of the four lost an account', lambda v: f'{v:,.0f}')
ax = axs[1, 1]; lab = ['early closes', 'new trades given room', 'R gained by new trades', 'R given up by closing early', 'net R from priority']
def pv(p):
    pr = p['from2022']['prio']; g = sum(v['R'] for v in pr['new_entries_by_ea'].values()); l = sum(v['R_if_held'] - v['R_at_close'] for v in pr['closed_by_ea'].values())
    return [pr['closes'], pr['new_trades_made_room'], g, l, g - l]
x = np.arange(len(lab))
for i in (1, 2, 3):
    vv = pv(Pp[i]); ax.bar(x + (i - 2) * .27, vv, .26, color=cols[i], label=names[i])
    for xi, a in zip(x, vv): ax.text(xi + (i - 2) * .27, a, f'{a:,.0f}', ha='center', va='bottom', fontsize=8)
ax.set_xticks(x, lab, fontsize=9); ax.legend(fontsize=9, frameon=False); ax.grid(axis='y', alpha=.25); ax.set_title('Priority closes on the 2022 path', fontsize=11)
for j, (n, t) in enumerate((('from2022', 'Blocked signals per EA, full run 2022 -> Dec 2026'), ('from2026', 'Blocked signals per EA, 2026 run'))):
    ax = axs[2, j]; ks = list(Pp[0][n]['blocked']['per_ea']); x = np.arange(len(ks))
    for i in range(4):
        b = Pp[i][n]['blocked']; ax.barh(x + (i - 1.5) * .2, [b['per_ea'].get(e, {}).get('blocked', 0) for e in ks], .19, color=cols[i], label=f"{names[i]}: {b['total']} blocked = {b['R']:+.1f}R if taken")
    for xi, e in zip(x, ks):
        ax.text(Pp[0][n]['blocked']['per_ea'][e]['blocked'] + 2, xi, '  |  '.join(f"{Pp[i][n]['blocked']['per_ea'].get(e, dict(blocked=0, R=0))['blocked']} ({Pp[i][n]['blocked']['per_ea'].get(e, dict(blocked=0, R=0))['R']:+.1f}R)" for i in range(4)), va='center', fontsize=7.5)
    ax.set_yticks(x, ks, fontsize=9); ax.invert_yaxis(); ax.legend(fontsize=9, frameon=False, loc='lower right'); ax.grid(axis='x', alpha=.25); ax.set_title(t + '  (P0 | P3 | P4 | P5)', fontsize=11)
    ax.set_xlim(0, max(Pp[0][n]['blocked']['per_ea'][e]['blocked'] for e in ks) * 2.0)
fig.suptitle('Steady priority system: P0 installed vs P3 (close any lower-ranked winner) vs P4 (only if >= +1R) vs P5 (only if >= +0.5R) - FTMO prices, in-sample', fontsize=14)
fig.tight_layout(rect=(0, 0, 1, .965)); fig.savefig(H / 'P5_COMPARE.png', dpi=80)
