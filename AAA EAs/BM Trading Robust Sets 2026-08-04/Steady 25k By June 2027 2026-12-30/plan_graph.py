import json
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; P = json.loads((H / 'PLAN2027.json').read_text())
S = [('A real FTMO history 2022-25', 'Like 2022-26 (best case)', '#2ca02c'), ('B stress MC, FTMO measured costs', 'With FTMO measured costs (realistic)', '#1f5fa8'),
     ('C out-of-sample 2017-20', 'Like 2017-20 (bad years)', '#d62728')]
fig, axs = plt.subplots(1, 3, figsize=(20, 6.6), gridspec_kw=dict(width_ratios=[1.3, 1.0, 1.1])); mo = list(P[S[0][0]]['months']); x = np.arange(len(mo))
ax = axs[0]
for k, lab, col in S:
    m = P[k]['months']; ax.plot(x, [m[q]['paid_mean'] for q in mo], color=col, lw=2.4, label=f"{lab}: year avg ${P[k]['year_paid_mean']:,}")
    ax.fill_between(x, [m[q]['paid_p25'] for q in mo], [m[q]['paid_p75'] for q in mo], color=col, alpha=.12)
ax.set_xticks(x, mo); ax.set_ylabel('USD paid to you (cumulative)'); ax.grid(alpha=.25); ax.legend(fontsize=9, frameon=False, loc='upper left')
ax.set_title('Money paid out by the end of each month (line = average, band = middle 50%)', fontsize=10.5)
ax = axs[1]
for k, lab, col in S:
    m = P[k]['months']; ax.plot(x, [m[q]['any_payout'] for q in mo], color=col, lw=2.4, marker='o', ms=4, label=lab)
ax.set_xticks(x, mo); ax.set_ylim(0, 100); ax.set_ylabel('% of accounts'); ax.grid(alpha=.25); ax.legend(fontsize=9, frameon=False, loc='lower right')
ax.set_title('Chance of at least one payout by the end of each month', fontsize=10.5)
ax = axs[2]; labs = ['payouts in 2027', 'challenges bought', 'lost an account %', 'nothing paid %']; xx = np.arange(4); w = .27
for i, (k, lab, col) in enumerate(S):
    v = [P[k]['payouts_mean'], P[k]['challenges_bought_mean'], P[k]['any_account_lost'], P[k]['zero_paid']]
    ax.bar(xx + (i - 1) * w, [v[0] * 10, v[1] * 10, v[2], v[3]], w - .02, color=col, label=lab)
    for j, vv in enumerate(v): ax.text(xx[j] + (i - 1) * w, (vv * 10 if j < 2 else vv) + 1, f'{vv:g}', ha='center', fontsize=8.5)
ax.set_xticks(xx, labs, fontsize=9); ax.set_yticks([]); ax.legend(fontsize=8.5, frameon=False, loc='upper right'); ax.grid(axis='y', alpha=.2)
ax.set_title('Per account in 2027 (first two bars scaled x10 for display)', fontsize=10.5)
fig.suptitle('Steady (current one-click build) - FTMO 1-Step $25k, 0.5% risk, start trading Mon 4 Jan 2027, payout every 30 days, new challenge bought after any loss', fontsize=12.5)
fig.tight_layout(); fig.savefig(H / 'PLAN2027.png', dpi=100)
for k, lab, col in S:
    m = P[k]['months']; print(lab); print('  ', ' | '.join(f"{q} {m[q]['any_payout']:.0f}% ${m[q]['paid_mean']:,}" for q in mo))
