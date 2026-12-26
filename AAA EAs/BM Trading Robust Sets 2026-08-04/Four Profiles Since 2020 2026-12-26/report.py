"""Tables + charts for the four 2020 paths (FTMO 1-Step $100k, fee $463, payout every 30 days at 90%, new challenge the day after a loss). -> SUMMARY.json, PATHS_GUARD.png, PATHS_NOGUARD.png, NET.png"""
import json
from collections import defaultdict
from datetime import date
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
H = Path(__file__).resolve().parent
P = {}
for f in H.glob('PATH-*.json'): P.update(json.loads(f.read_text()))
NAME = {'CUR': 'Current Best 1-Step 12', 'STEADY': 'Steady 12', 'PLUS16': 'Best Plus 16', 'AGG_SKIP': 'Aggressive Top EAs'}
COL = {'CUR': '#2a78d6', 'STEADY': '#1a9e5f', 'PLUS16': '#e8590c', 'AGG_SKIP': '#8e44ad'}
S = {}
for g in ('guard', 'noguard'):
    for k in NAME:
        r = P[f'{k}_100000_{g}']; ev = r['events']; yr = defaultdict(float); npay = 0
        for m, v in r['months'].items(): yr[m[:4]] += v['payout'] - v['fees']; npay += v['payout'] > 0
        fl = [e for e in ev if e['phase'] == 'funded']
        S[f'{k}_{g}'] = dict(challenges=r['challenges'], passed=sum(e['kind'] == 'Y' for e in ev), challenge_lost=sum(e['kind'] == 'X' and e['phase'] == 'challenge' for e in ev),
                             funded_lost=sum(e['kind'] == 'X' and e['phase'] == 'funded' for e in ev), alive_now=any(e['kind'] == 'alive' for e in ev),
                             fees=r['fees'], payouts=r['payouts'], net=r['net'], payout_months=npay, avg_month=round(r['net'] / 83.5),
                             first_pass=next(e['date'] for e in ev if e['kind'] == 'Y'), years={y: round(v) for y, v in sorted(yr.items())},
                             trades=sum(v['trades'] for v in r['months'].values()))
        print(g, k, S[f'{k}_{g}'])
(H / 'SUMMARY.json').write_text(json.dumps(S, indent=1))
for g, title in (('guard', 'WITH the FTMO guard (as installed)'), ('noguard', 'WITHOUT a guard')):
    fig, axs = plt.subplots(4, 1, figsize=(13, 13), sharex=True)
    for ax, k in zip(axs, NAME):
        r = P[f'{k}_100000_{g}']; pts = r['points']; s = S[f'{k}_{g}']
        for n in sorted({p[3] for p in pts}):
            for ph, ls in (('C', ':'), ('F', '-')):
                q = [p for p in pts if p[3] == n and p[2] == ph]
                if q: ax.plot([date.fromisoformat(p[0]) for p in q], [p[1] / 1000 for p in q], ls, color=COL[k], lw=1.3)
        for e in r['events']:
            if e['kind'] in ('X', 'Y') and e['date']:
                y = [p[1] for p in pts if p[0] <= e['date'] and p[3] == e['n']]; y = y[-1] if y else 1e5
                ax.annotate(e['kind'], (date.fromisoformat(e['date']), y / 1000), color='#c62828' if e['kind'] == 'X' else '#1b7a3a', fontsize=13, fontweight='bold', ha='center', va='center')
        ax.axhline(100, color='#bbb', lw=.8); ax.axhline(90, color='#e57373', lw=.8, ls='--')
        ax.set_title(f"{NAME[k]}:  {s['challenges']} challenges bought, {s['challenge_lost'] + s['funded_lost']} accounts lost  |  net ${s['net']:,.0f} after fees", loc='left', fontsize=11)
        ax.set_ylabel('Balance ($k)'); ax.grid(alpha=.25)
    axs[0].xaxis.set_major_locator(md.YearLocator())
    fig.suptitle(f'FTMO 1-Step $100k from 1 Jan 2020, {title}, 0.5% per EA\nY = challenge passed, X = account lost (new challenge the next day). Dotted = challenge, solid = funded (balance resets at each 30-day payout).', fontsize=10.5)
    fig.tight_layout(); fig.savefig(H / f'PATHS_{g.upper()}.png', dpi=115); plt.close(fig)
fig, axs = plt.subplots(1, 2, figsize=(14, 5.5), sharey=True)
for ax, g, t in ((axs[0], 'guard', 'With guard'), (axs[1], 'noguard', 'No guard')):
    for k in NAME:
        r = P[f'{k}_100000_{g}']; c = 0; xs = []; ys = []
        for m, v in r['months'].items(): c += v['payout'] - v['fees']; xs.append(date.fromisoformat(m + '-15')); ys.append(c / 1000)
        ax.step(xs, ys, where='post', color=COL[k], lw=2, label=f"{NAME[k]}  ${c/1000:,.0f}k")
        for e in r['events']:
            if e['kind'] == 'X' and e['date']:
                d = e['date'][:7]; yy = [y for x, y in zip(xs, ys) if x.isoformat()[:7] <= d]; ax.plot(date.fromisoformat(e['date']), yy[-1] if yy else 0, 'x', color=COL[k], ms=7, mew=2)
    ax.set_title(f'{t}: money in your pocket (payouts - fees). x = account lost', loc='left'); ax.grid(alpha=.25); ax.legend(frameon=False, loc='upper left')
axs[0].set_ylabel('Cumulative net ($k)'); fig.suptitle(r'FTMO 1-Step \$100k since 1 Jan 2020 - one account at a time, restart after every loss (fee \$463)', fontsize=11)
fig.tight_layout(); fig.savefig(H / 'NET.png', dpi=115)
