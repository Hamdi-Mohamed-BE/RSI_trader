import json
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d = json.load(open('TAKEN.json')); fig, ax = plt.subplots(1, 2, figsize=(16, 8))
for a, (p, title) in zip(ax, (('from2022', 'One account from 2022'), ('from2026', '2026 only'))):
    rows = sorted(d[p]['rows'], key=lambda r: -(r['taken'] + r['blocked'])); y = range(len(rows))
    a.barh(y, [r['taken'] for r in rows], color='#2a6fdb', label='taken')
    a.barh(y, [r['blocked'] for r in rows], left=[r['taken'] for r in rows], color='#d64545', label='blocked')
    for i, r in enumerate(rows):
        a.text(r['taken'] + r['blocked'] + 5 * (1 if p == 'from2022' else 0.2), i, f"taken {r['R']:+.1f}R  |  blocked {r['blocked']} ({r['blocked_pct']:.0f}%) {r['blocked_R']:+.1f}R", va='center', fontsize=8.5)
    a.set_yticks(list(y)); a.set_yticklabels([r['ea'] for r in rows]); a.invert_yaxis(); a.legend(loc='lower right', frameon=False)
    t = d[p]['totals']; b = d[p]['blocked']
    a.set_title(f"{title}: taken {t['trades']} trades {t['R']:+.1f}R PF {t['PF']}  |  blocked {b['total']} signals {b['R']:+.1f}R", fontsize=10.5)
    a.set_xlabel('signals'); a.set_xlim(0, max(r['taken'] + r['blocked'] for r in rows) * 1.75)
fig.suptitle('Steady 12 installed (guarded FTMO 1-Step $100k 0.5%, FTMO prices, simulation): signals taken vs blocked per EA', fontsize=13)
fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig('TAKEN.png', dpi=110)
