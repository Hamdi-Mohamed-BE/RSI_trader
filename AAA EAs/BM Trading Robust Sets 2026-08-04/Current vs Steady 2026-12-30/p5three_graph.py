import json
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d = json.load(open('P5_THREE.json')); V = list(d); col = ['#9aa4b1', '#2a6fdb', '#1e9e6a']; P = ('starts 2020-21', 'starts 2022-25', 'starts 2020-25')
M = (('pass_60', 'Pass within 60 days %'), ('failed', 'Challenge lost %'), ('funded_lost_any', 'Funded accounts lost %'), ('total_3y_mean', '3-year funded total, mean \\$k'))
fig, ax = plt.subplots(2, 3, figsize=(17, 9)); ax = ax.ravel()
for a, (k, t) in zip(ax, M):
    for i, v in enumerate(V):
        vals = [d[v][p][k] / (1000 if k == 'total_3y_mean' else 1) for p in P]; xs = [j + (i - 1) * 0.27 for j in range(3)]
        a.bar(xs, vals, 0.27, color=col[i], label=v)
        for x, y in zip(xs, vals): a.text(x, y, f"{y:.0f}" if k == 'total_3y_mean' else f"{y:.1f}", ha='center', va='bottom', fontsize=8)
    a.set_xticks(range(3)); a.set_xticklabels(['2020-21 starts', '2022-25 starts', 'all 2020-25']); a.set_title(t, fontsize=11)
ax[0].legend(frameon=False, fontsize=9)
a = ax[4]; paths = ('2020-01-02', '2022-01-03', '2026-01-01')
for i, v in enumerate(V):
    vals = [d[v]['paths'][p]['net'] / 1000 for p in paths]; xs = [j + (i - 1) * 0.27 for j in range(3)]; a.bar(xs, vals, 0.27, color=col[i])
    for x, y, p in zip(xs, vals, paths): q = d[v]['paths'][p]; a.text(x, y, f"{y:.0f}\n{q['challenges']}ch/{q['funded_lost']}L", ha='center', va='bottom', fontsize=7.5)
a.set_xticks(range(3)); a.set_xticklabels(['from 2020', 'from 2022', '2026']); a.set_title('One account: net \\$k (challenges / funded lost)', fontsize=11); a.set_ylim(0, 560)
a = ax[5]; a.axis('off')
a.text(0, 0.95, "P0 installed: no priority closes\nP5 all EAs: any EA closes lower-ranked trades at >= +0.5R\nP5 three only: only Morning Momentum, Overnight Bias ORB, NEB\n   may close other EAs' trades at >= +0.5R\n\nStream: 2020 FTMO gold/USDJPY/BTC + Dukascopy US100\n2021 Exness (FTMO 2021 gold / USDJPY data bad)\n2022 -> FTMO prices\nGuarded FTMO 1-Step \\$100k 0.5%, payout every 30 days, fee \\$463", va='top', fontsize=10)
fig.suptitle('Steady 12: priority close for the three most-blocked EAs vs P5 all EAs vs installed (simulation)', fontsize=13); fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig('P5_THREE.png', dpi=110)
