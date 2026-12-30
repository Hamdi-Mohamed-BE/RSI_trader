"""MC.json (+ HISTORY.json) -> MC_STRESS.png, MC_TABLE.json"""
import json
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; import sys
MCF, KEY, OUTN, TITLE = (sys.argv[1:5] if len(sys.argv) > 4 else ('MC.json', 'Steady (current)', 'MC_STRESS', 'Steady (current one-click, 14 charts)'))
M = json.loads((H / MCF).read_text())
ORDER = ['L0 base', 'F1 FTMO live slippage only: +0.01R', 'F2 FTMO measured: slippage + FTMO price gap per symbol', 'R1 weak regime: weeks only from 2022-2023',
         'L1 +0.05R cost', 'L2 +0.10R cost, losses x1.15', 'L3 HARD: +0.10R, losses x1.25, 15% wins removed', 'L4 WORST: L3 + half the weeks from the worst 25%']
SHORT = ['Base', 'FTMO live\nslippage', 'FTMO measured\ncosts', 'Weak years\n2022-23 only', '+0.05R cost', '+0.10R cost\nlosses x1.15', 'HARD\n+0.10R, x1.25,\n15% wins gone', 'WORST\nHARD + bad\nweeks x2']
L = [(s, M[f'{KEY} | {k}']['summary']) for s, k in zip(SHORT, ORDER) if f'{KEY} | {k}' in M]
x = np.arange(len(L)); lab = [s for s, _ in L]; S = [v for _, v in L]
fig, axs = plt.subplots(2, 2, figsize=(18, 11.5))
ax = axs[0, 0]; w = .2
for i, (k, c, nm) in enumerate([(0, '#9ecae1', '<=30 d'), (1, '#4292c6', '<=60 d'), (2, '#2171b5', '<=90 d'), (3, '#08306b', '<=180 d')]):
    v = [s['pass_within_30_60_90_180'][k] for s in S]; ax.bar(x + (i - 1.5) * w, v, w - .02, color=c, label=f'passed {nm}')
    if k == 3:
        for xx, vv in zip(x + (i - 1.5) * w, v): ax.text(xx, vv + 1, f'{vv:g}', ha='center', fontsize=7.5)
ax.set_xticks(x, lab, fontsize=8); ax.set_ylim(0, 108); ax.set_ylabel('% of challenges'); ax.grid(axis='y', alpha=.25); ax.legend(fontsize=8, ncol=4, frameon=False, loc='upper right')
ax.set_title('Challenge: how fast it passes under each stress case', fontsize=10.5)
ax = axs[0, 1]; w = .26
for i, (key, c, nm) in enumerate([('challenge_lost_pct', '#ef8a62', 'challenge lost'), ('funded_lost_12m_pct', '#b2182b', 'funded account lost within 12 months'), ('any_loss_pct', '#67001f', 'any account lost (per start)')]):
    v = [s[key] for s in S]; ax.bar(x + (i - 1) * w, v, w - .02, color=c, label=nm)
    for xx, vv in zip(x + (i - 1) * w, v): ax.text(xx, vv + 1, f'{vv:g}', ha='center', fontsize=7.5)
ax.set_xticks(x, lab, fontsize=8); ax.set_ylim(0, 108); ax.set_ylabel('%'); ax.grid(axis='y', alpha=.25); ax.legend(fontsize=8, frameon=False, loc='upper left')
ax.set_title('How often an account is lost', fontsize=10.5)
ax = axs[1, 0]
for i, s in enumerate(S):
    p5, p10, p25, p50, p75 = [v / 1000 if v is not None else 0 for v in s['paid_12m_usd_p5_p10_p25_p50_p75']]
    ax.add_patch(plt.Rectangle((i - .3, p25), .6, p75 - p25, color='#4292c6', alpha=.7)); ax.plot([i - .3, i + .3], [p50, p50], color='#08306b', lw=2.5)
    ax.plot([i, i], [p5, p25], color='#555', lw=1); ax.plot([i - .12, i + .12], [p5, p5], color='#555', lw=1)
    ax.text(i + .33, p50, f'${p50:,.0f}k', va='center', fontsize=8); ax.text(i, -6, f"{s['paid_12m_zero_pct']}%\nzero", ha='center', fontsize=7.5, color='#b2182b')
ax.set_xticks(x, lab, fontsize=8); ax.set_xlim(-.6, len(S) - .2); ax.set_ylim(-12, max(s['paid_12m_usd_p5_p10_p25_p50_p75'][4] for s in S) / 1000 * 1.15)
ax.axhline(0, color='k', lw=.6); ax.set_ylabel('USD thousands'); ax.grid(axis='y', alpha=.25)
ax.set_title('Funded: payouts in the first 12 months per $100k account\n(box = middle half, line = median, whisker = worst 5%, red = share paid nothing)', fontsize=10)
ax = axs[1, 1]; w = .2
for i, (key, j, c, nm) in enumerate([('challenge_worst_day_pct_p50_p95_p99_worst', 1, '#fdae61', 'worst day, bad case (1 in 20)'), ('challenge_worst_day_pct_p50_p95_p99_worst', 3, '#d7191c', 'worst day, worst of all'),
                                     ('challenge_lowest_balance_pct_p50_p95_p99_worst', 1, '#abd9e9', 'lowest balance, 1 in 20'), ('challenge_lowest_balance_pct_p50_p95_p99_worst', 2, '#2c7bb6', 'lowest balance, 1 in 100')]):
    v = [s[key][j] for s in S]; ax.bar(x + (i - 1.5) * w, v, w - .02, color=c, label=nm)
    for xx, vv in zip(x + (i - 1.5) * w, v): ax.text(xx, vv + .15, f'{vv:.1f}', ha='center', fontsize=6.5)
ax.axhline(3, color='#d7191c', ls='--', lw=1); ax.text(len(S) - .5, 3.1, 'FTMO daily limit 3%', ha='right', fontsize=8, color='#d7191c')
ax.axhline(10, color='#2c7bb6', ls='--', lw=1); ax.text(len(S) - .5, 10.1, 'FTMO max loss 10%', ha='right', fontsize=8, color='#2c7bb6')
ax.set_xticks(x, lab, fontsize=8); ax.set_ylabel('% of the $100k account (closed)'); ax.grid(axis='y', alpha=.25); ax.legend(fontsize=7.5, frameon=False, loc='upper left', ncol=2)
ax.set_title('Challenge: worst day and lowest balance (% below the start)', fontsize=10.5)
n = S[0]['accounts']
fig.suptitle(f'{TITLE} - stress Monte Carlo, FTMO 1-Step $100k, 0.5% per trade, guard as installed. Whole weeks drawn at random from FTMO-price weeks 2022-2026; {n:,} accounts per case', fontsize=12)
fig.tight_layout(); fig.savefig(H / f'{OUTN}.png', dpi=100)
(H / f'{OUTN}_TABLE.json').write_text(json.dumps({s: v for s, v in L}, indent=1)); print('ok', len(L))
