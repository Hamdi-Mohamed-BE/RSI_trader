import json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; d = json.loads((H / 'SIDE.json').read_text()); b = json.loads((H / 'BLOCKED2026.json').read_text()); w = json.loads((H / 'WHATIF2026.json').read_text())
C, S = d['Current 12'], d['Steady']; col = ['#9aa4b2', '#1f5fa8']
fig, axs = plt.subplots(2, 3, figsize=(22, 11))
def bars(ax, labels, cv, sv, title, fmt):
    x = np.arange(len(labels)); ax.bar(x - .2, cv, .38, color=col[0], label='Current 12'); ax.bar(x + .2, sv, .38, color=col[1], label='Steady')
    for xi, a, c in zip(x, cv, sv): ax.text(xi - .2, a, fmt(a), ha='center', va='bottom', fontsize=8.5); ax.text(xi + .2, c, fmt(c), ha='center', va='bottom', fontsize=8.5)
    ax.set_xticks(x, labels, fontsize=9); ax.set_title(title, fontsize=11); ax.legend(fontsize=9, frameon=False); ax.grid(axis='y', alpha=.25)
bars(axs[0, 0], ['pass <=30 d', 'pass <=60 d', 'pass <=90 d', 'pass at all', 'challenge lost'], [C['challenge'][k] for k in ('pass_30', 'pass_60', 'pass_90', 'pass_total', 'failed')],
     [S['challenge'][k] for k in ('pass_30', 'pass_60', 'pass_90', 'pass_total', 'failed')], 'FTMO 1-Step $100k challenge (1,030 weekday starts 2022-25)', lambda v: f'{v:.1f}%')
bars(axs[0, 1], ['days to pass (mean)', 'days to pass (median)', 'first payout day (mean)'], [C['challenge']['days_mean'], C['challenge']['days_median'], C['funded']['first_payout_day_mean']],
     [S['challenge']['days_mean'], S['challenge']['days_median'], S['funded']['first_payout_day_mean']], 'Days', lambda v: f'{v:.0f}')
bars(axs[0, 2], ['first payout (mean)', 'per month while funded (mean)'], [C['funded']['first_payout_mean'], C['funded']['per_month_mean']], [S['funded']['first_payout_mean'], S['funded']['per_month_mean']],
     'Payouts ($, 90% split)', lambda v: f'${v:,.0f}')
bars(axs[1, 0], ['funded lost <=12 m', 'funded lost <=3 y'], [C['funded']['lost_12m_pct'], C['funded']['lost_3y_pct']], [S['funded']['lost_12m_pct'], S['funded']['lost_3y_pct']], 'Funded accounts lost', lambda v: f'{v:.0f}%')
bars(axs[1, 1], ['3-y total (mean)', 'path 2022 -> now (net)', 'path 2026 (net)'], [C['funded']['total_3y_mean'], C['paths']['from2022']['net'], C['paths']['from2026']['net']],
     [S['funded']['total_3y_mean'], S['paths']['from2022']['net'], S['paths']['from2026']['net']], 'Money ($)', lambda v: f'${v / 1000:,.0f}k')
ax = axs[1, 2]; pe = b['per_ea']; ks = list(pe); x = np.arange(len(ks)); v = [pe[k]['R'] for k in ks]
ax.barh(x, v, color=['#2e7d4f' if a > 0 else '#c0392b' for a in v])
for xi, k in zip(x, ks): ax.text(max(pe[k]['R'], 0) + .3, xi, f"{pe[k]['blocked']} blocked, {pe[k]['R']:+.1f}R (${pe[k]['usd']:,})", va='center', ha='left', fontsize=8)
ax.set_yticks(x, ks, fontsize=8.5); ax.invert_yaxis(); ax.axvline(0, color='black', lw=.6); ax.grid(axis='x', alpha=.25)
ax.set_title(f"Steady 2026: {b['total']['blocked']} trades blocked by the guard = {b['total']['R']:+.1f}R if taken\n(+ {b['total']['shrunk']} shrunk). Taking them: net ${w['B guard without the room caps (blocked trades taken)']['net']:,} but funded LOST 2026-04-23, vs ${w['A installed guard']['net']:,} never lost", fontsize=10)
fig.suptitle('Current 12 vs Steady on FTMO 1-Step $100k (FTMO prices + swaps, installed guard rules, 0.5% risk) - in-sample simulation', fontsize=13)
fig.tight_layout(rect=(0, 0, 1, .95)); fig.savefig(H / 'SIDE.png', dpi=90)
