import json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; o = json.loads((H / 'OVERFIT.json').read_text()); rr = json.loads((H / 'OVERFIT_RANDOM.json').read_text()); fit = json.loads((H / 'FIT.json').read_text())
fs = fit['fit']['fit_stats']; runs = rr['runs']
fig, axs = plt.subplots(1, 3, figsize=(22, 6.8))
ax = axs[0]; w = o['walk_forward']; lab = ['reel claim', 'fit 2020-26\n(all years searched)', 'FTMO only\n2021-26', 'chosen on 2020-23\n(in sample)', 'same, traded\n2024-26', '2017-19\nnever searched']
pf = [1.7, fs['PF'], o['ftmo_only']['total']['PF'], w['in_sample']['PF'], w['out_2024_26']['PF'], fit['test_2017_2019']['PF']]
wr = [68, fs['win'], o['ftmo_only']['total']['win'], w['in_sample']['win'], w['out_2024_26']['win'], fit['test_2017_2019']['win']]
x = np.arange(len(lab)); cols = ['grey', '#2e7d4f', '#2e7d4f', '#2e7d4f', '#c0392b', '#c0392b']
ax.bar(x, pf, color=cols); ax.axhline(1.7, color='grey', ls='--', lw=.8); ax.axhline(1.0, color='black', lw=.6)
for xi, p, w_ in zip(x, pf, wr): ax.text(xi, p + .03, f'PF {p:.2f}\nwin {w_}%', ha='center', fontsize=8.5)
ax.set_xticks(x, lab, fontsize=8.5); ax.set_ylabel('profit factor'); ax.set_title('Fitted years (green) vs years the fit never saw (red)', fontsize=10.5); ax.set_ylim(0, 2.6)
ax = axs[1]; v = [r['stats']['PF'] for r in runs]; ax.hist(v, bins=12, color='#9aa5b1'); ax.axvline(fs['PF'], color='#2e7d4f', lw=2.5, label=f"real calendars: PF {fs['PF']}")
ax.axvline(1.7, color='grey', ls='--', label='reel claim PF 1.7'); ax.legend(fontsize=9, frameon=False)
ax.set_xlabel('best-fit PF found with RANDOM event dates (30 seeds)'); ax.set_ylabel('seeds')
nmeet = sum(1 for r in runs if r['n_meet'] > 0)
ax.set_title(f"Same search on fake calendars: {nmeet}/30 seeds hit ALL 4 claims,\nmedian best fit PF {np.median(v):.2f}, win {np.median([r['stats']['win'] for r in runs]):.0f}%, {np.median([r['stats']['pos_years'] for r in runs]):.0f}/7 years", fontsize=10.5)
ax = axs[2]; nm = [r['n_meet'] for r in runs]; ax.bar(range(len(nm)), sorted(nm, reverse=True), color='#9aa5b1'); ax.axhline(rr['real_n_meet'], color='#2e7d4f', lw=2.5)
ax.text(len(nm) * .35, rr['real_n_meet'] * 1.03, f"real calendars: {rr['real_n_meet']:,} of 7,775 combinations meet all 4", color='#2e7d4f', fontsize=9)
ax.set_xlabel('random-calendar seeds (sorted)'); ax.set_ylabel('combinations meeting all 4 claims'); ax.set_title('Real event dates do carry SOME information (more combinations qualify)', fontsize=10.5)
d = o['dsr']; fig.suptitle(f"Event Stack best fit - overfitting checks: deflated Sharpe {d['DSR']} (< 0.95), loses its stats on unseen years, random dates reach the claims in {nmeet}/30 seeds -> OVERFIT", fontsize=12.5)
fig.tight_layout(rect=(0, 0, 1, .93)); fig.savefig(H / 'OVERFIT.png', dpi=90)
