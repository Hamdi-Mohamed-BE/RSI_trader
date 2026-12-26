import json
from datetime import date
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
H = Path(__file__).resolve().parent; P = json.loads((H / 'PATH2026_BUILT.json').read_text())
NAME = {'CUR': 'Current 12-EA profile', 'P3_PICK': 'Steady 12 as built (current - Nasdaq 5M + NQ Box B2 + BTC Gold Breakout, BTC weekdays only)'}
for size in (100000, 25000):
    fig, axs = plt.subplots(3, 1, figsize=(13, 11), sharex=True, gridspec_kw=dict(height_ratios=[1, 1, 0.9]))
    for ax, k, col in ((axs[0], 'CUR', '#7a7a7a'), (axs[1], 'P3_PICK', '#1f5fbf')):
        r = P[f'{k}_{size}']; pts = r['points']
        for n in sorted({p[3] for p in pts}):
            for ph, ls in (('C', ':'), ('F', '-')):
                s = [p for p in pts if p[3] == n and p[2] == ph]
                if s: ax.plot([date.fromisoformat(p[0]) for p in s], [p[1] for p in s], ls, color=col, lw=1.3)
        for e in r['events']:
            if e['kind'] in ('X', 'Y') and e['date']:
                d = date.fromisoformat(e['date']); y = [p[1] for p in pts if p[0] <= e['date'] and p[3] == e['n']]; y = y[-1] if y else size
                ax.annotate(e['kind'], (d, y), color='#c62828' if e['kind'] == 'X' else '#2e7d32', fontsize=15, fontweight='bold', ha='center', va='center')
        ax.axhline(size, color='#bbb', lw=.8); ax.axhline(size * .9, color='#e57373', lw=.8, ls='--')
        ax.set_title(f"{NAME[k]}: {r['challenges']} challenge(s), payouts ${r['payouts']:,.0f}, fees ${r['fees']:,}, net ${r['net']:,.0f}", fontsize=10.5, loc='left')
        ax.set_ylabel(f'Account balance ($)'); ax.grid(alpha=.25)
    ax = axs[2]
    for k, col in (('CUR', '#7a7a7a'), ('P3_PICK', '#1f5fbf')):
        r = P[f'{k}_{size}']; c = 0; xs = []; ys = []
        for m, v in r['months'].items(): c += v['payout'] - v['fees']; xs.append(date.fromisoformat(m + '-15')); ys.append(c)
        ax.step(xs, ys, where='post', color=col, lw=2, label=NAME[k].split(' (')[0])
    ax.set_ylabel('Cumulative payouts - fees ($)'); ax.legend(frameon=False, loc='upper left'); ax.grid(alpha=.25)
    axs[0].xaxis.set_major_locator(md.MonthLocator())
    fig.suptitle(f'FTMO 1-Step ${size//1000}k from 2026-01-01, guard as installed, 0.5% risk, payout every 30 days (90%). Y = challenge passed, X = account lost (new challenge next day).\n'
                 'Dotted = challenge, solid = funded (balance drops back to start at each payout); red dashed = 10% loss line from the start. Simulation on past data, not a forecast.', fontsize=9.5)
    fig.tight_layout(); fig.savefig(H / f'PATH2026_BUILT_{size//1000}k.png', dpi=120)
# monthly tables
for size in (100000, 25000):
    lines = [f'## ${size//1000}k - payouts per month (current / new)', '| Year | ' + ' | '.join(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']) + ' | Year total |', '|' + '---|' * 14]
    for y in range(2026, 2027):
        cells = []; tc = tn = 0
        for mo in range(1, 13):
            m = f'{y}-{mo:02d}'; a = P[f'CUR_{size}']['months'].get(m, {}); b = P[f'P3_PICK_{size}']['months'].get(m, {})
            pa = a.get('payout', 0) - a.get('fees', 0); pb = b.get('payout', 0) - b.get('fees', 0); tc += pa; tn += pb
            def f(v, r): return ('X ' if r and r.get('lost') else '') + (f'{v/1000:+.1f}k' if v else '0')
            cells.append(f'{f(pa, None)} / {f(pb, None)}')
        lines.append(f'| {y} | ' + ' | '.join(cells) + f' | {tc/1000:+.1f}k / {tn/1000:+.1f}k |')
    print('\n'.join(lines))
