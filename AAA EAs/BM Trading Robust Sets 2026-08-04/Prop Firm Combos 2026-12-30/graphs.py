import json
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; plt.rcParams['text.usetex'] = False; plt.rcParams['text.parse_math'] = False
C = json.load(open('COMBOS.json')); R = json.load(open('RECENT.json'))
FN = {'F1S': 'FTMO 1-Step', 'FTMO_2S': 'FTMO 2-Step', 'FP_STD': 'FundingPips Std+Swing', 'FP_PRO': 'FundingPips Pro+Swing', 'T5_HS': 'The5ers HS', 'FN_2S25': 'FundedNext $25k'}
PN = {'STD': 'Steady', 'STD_NO': 'Steady (no-opp)', 'STD_FP': 'Steady (no-opp)', 'NDX_NO': 'Steady US100 part', 'NDX_FP': 'Steady US100 part', 'GJB_NO': 'Steady gold/JPY/BTC part', 'GJB_FP': 'Steady gold/JPY/BTC part',
      'PA_NO': 'Profile A', 'PA_FP': 'Profile A', 'PB_NO': 'Profile B', 'PB_FP': 'Profile B'}
lab = lambda k: f"{PN[k.split('|')[1]]} @ {FN[k.split('|')[0]]}"   # noqa: E731
S = [x for x in C['singles'] if x['accounts'][0] in R]; S.sort(key=lambda x: -x['net_median'])
fig, ax = plt.subplots(1, 2, figsize=(18, 11), sharey=True); y = range(len(S))
k = [x['accounts'][0] for x in S]
ax[0].barh(y, [x['net_median'] / 1e3 for x in S], color='#2a6fdb'); ax[0].errorbar([x['net_median'] / 1e3 for x in S], y, xerr=[[ (x['net_median'] - x['net_p10']) / 1e3 for x in S], [0] * len(S)], fmt='none', ecolor='#333', capsize=2)
for i, x in enumerate(S): ax[0].text(x['net_median'] / 1e3 + 3, i, f"${x['net_median'] / 1e3:.0f}k  (p10 ${x['net_p10'] / 1e3:.0f}k)  funded<=90d {x['any_funded_90']:.0f}%", va='center', fontsize=8)
ax[0].set_yticks(list(y)); ax[0].set_yticklabels([lab(a) for a in k], fontsize=9); ax[0].invert_yaxis(); ax[0].set_xlim(0, 330)
ax[0].set_title('Net 3-year income per account (payouts - fees, rebuy after a loss)\nstarts 2020-23 = SAME years the guards were searched on (in-sample)', fontsize=10.5); ax[0].set_xlabel('$k')
ax[1].barh(y, [R[a]['net12_median'] / 1e3 for a in k], color='#1e9e6a')
for i, a in enumerate(k): ax[1].text(R[a]['net12_median'] / 1e3 + 1, i, f"${R[a]['net12_median'] / 1e3:.0f}k  (p10 ${R[a]['net12_p10'] / 1e3:.0f}k)  funded<=90d {R[a]['funded_90']:.0f}%  losses {R[a]['losses_mean']:.2f}", va='center', fontsize=8)
ax[1].set_xlim(0, 110); ax[1].set_title('Net 12-month income, starts 2024-25 (guards never saw these starts;\n2024-26 was a strong period for these EAs)', fontsize=10.5); ax[1].set_xlabel('$k')
fig.suptitle('Single accounts: Steady (and its US100 / gold-JPY-BTC halves), Profile A, B on each prop firm, 0.5% per EA, simulation', fontsize=13); fig.tight_layout(rect=(0, 0, 1, 0.96)); fig.savefig('SINGLES.png', dpi=105)
rows = []
for fam, name in (('COPY STD', 'COPY Steady'), ('SPLIT', 'SPLIT Steady US100 / gold-JPY-BTC'), ('COPY PA', 'COPY Profile A'), ('COPY PB', 'COPY Profile B')):
    for n in (2, 3, 4):
        for x in [x for x in C[fam] if len(x['accounts']) == n][:2]: rows.append((name, n, x))
fig, a = plt.subplots(figsize=(18, 12)); y = range(len(rows)); col = {'COPY Steady': '#2a6fdb', 'SPLIT Steady US100 / gold-JPY-BTC': '#e08a1e', 'COPY Profile A': '#1e9e6a', 'COPY Profile B': '#8a5cc2'}
a.barh(y, [r[2]['net_median'] / 1e3 for r in rows], color=[col[r[0]] for r in rows])
a.errorbar([r[2]['net_median'] / 1e3 for r in rows], y, xerr=[[(r[2]['net_median'] - r[2]['net_p10']) / 1e3 for r in rows], [0] * len(rows)], fmt='none', ecolor='#333', capsize=2)
for i, (fam, n, x) in enumerate(rows):
    a.text(x['net_median'] / 1e3 + 5, i, f"${x['net_median'] / 1e3:.0f}k (p10 ${x['net_p10'] / 1e3:.0f}k) | fees ${x['fees_mean']:,} | any funded<=90d {x['any_funded_90']:.0f}% | " + ' + '.join(lab(k).split(' @ ')[1] + ('' if fam.startswith('COPY') else ' (' + lab(k).split(' @ ')[0].replace('Steady ', '').replace(' part', '') + ')') for k in x['accounts']), va='center', fontsize=8)
a.set_yticks(list(y)); a.set_yticklabels([f"{r[0]} - {r[1]} accounts" for r in rows], fontsize=9); a.invert_yaxis(); a.set_xlim(0, 1650); a.set_xlabel('net 3-year income, $k (median of starts 2020-23, all accounts together)')
a.set_title('Best allowed combos (no opposite positions across accounts): top 2 per family and size. In-sample, rules as read 2026-12-24', fontsize=12)
fig.tight_layout(); fig.savefig('COMBOS.png', dpi=105)
