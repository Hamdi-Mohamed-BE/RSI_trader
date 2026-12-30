"""RESULTS.json -> FIXED_VS_DYNAMIC.png, SUMMARY.json"""
import json
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
from matplotlib.ticker import FuncFormatter
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; R = json.loads((H / 'RESULTS.json').read_text())
COL = {'DYNAMIC': '#1f5fa8', 'FIXED': '#e08a1e'}
fig = plt.figure(figsize=(17, 12)); gs = fig.add_gridspec(3, 2, height_ratios=[1.1, 1, 1])
summ = {}
for j, prof in enumerate(('Steady', 'Current 12')):
    ax = fig.add_subplot(gs[0, j])
    for m in ('DYNAMIC', 'FIXED'):
        v = R[f'{prof} {m}']; ps = v['per_start']; n = len(ps); d = np.array([r.get('pass_days', 10**6) for r in ps])
        x = np.arange(1, 181); y = [100 * (d <= k).sum() / n for k in x]; h = v['history']['all starts']
        ax.plot(x, y, color=COL[m], lw=2.2, label=f"{m.lower()}: 30 d {h['pass_30']}%  60 d {h['pass_60']}%  180 d {h['pass_180']}%  lost {h['lost']}%")
        summ[f'{prof} {m}'] = dict(h, paths=v['paths'])
    for k in (30, 60, 90): ax.axvline(k, color='#999', lw=.8, ls=':')
    ax.set_title(f'{prof}: share of challenges passed by day (FTMO 1-Step $100k, 1,030 weekday starts 2022-25)', fontsize=10)
    ax.set_xlabel('days since start'); ax.set_ylabel('% passed'); ax.set_ylim(0, 100); ax.grid(alpha=.25); ax.legend(fontsize=8.5, loc='lower right', frameon=False)
ax = fig.add_subplot(gs[1, 0]); labs = ['pass <=30 d', 'pass <=60 d', 'pass <=90 d', 'pass <=180 d', 'challenge lost', 'funded lost 12 m']
keys = ['pass_30', 'pass_60', 'pass_90', 'pass_180', 'lost', 'funded_lost_12m_pct']; w = .19; x = np.arange(len(keys))
for i, (prof, m) in enumerate([(p, m) for p in ('Steady', 'Current 12') for m in ('DYNAMIC', 'FIXED')]):
    vals = [summ[f'{prof} {m}'][k] for k in keys]; b = ax.bar(x + (i - 1.5) * w, vals, w - .02, color=COL[m], alpha=1 if prof == 'Steady' else .55, label=f'{prof} {m.lower()}')
    for xx, vv in zip(x + (i - 1.5) * w, vals): ax.text(xx, vv + 1, f'{vv:g}', ha='center', fontsize=6.5, rotation=90)
ax.set_xticks(x, labs, fontsize=8.5); ax.set_ylabel('%'); ax.set_ylim(0, 118); ax.grid(axis='y', alpha=.25); ax.legend(fontsize=8, ncol=2, frameon=False)
ax.set_title('Pass and loss rates (solid = Steady, light = Current 12)', fontsize=10)
ax = fig.add_subplot(gs[1, 1]); data = []; names = []
for prof in ('Steady', 'Current 12'):
    for m in ('DYNAMIC', 'FIXED'):
        ps = [r for r in R[f'{prof} {m}']['per_start'] if r.get('full3y')]; data.append([sum(p for _, p in r.get('pays', [])) / 1000 for r in ps]); names.append(f'{prof}\n{m.lower()}')
bp = ax.boxplot(data, tick_labels=names, patch_artist=True, showfliers=False, widths=.55)
for patch, nm in zip(bp['boxes'], names): patch.set_facecolor(COL['FIXED' if 'fixed' in nm else 'DYNAMIC']); patch.set_alpha(.75)
for i, d in enumerate(data): ax.text(i + 1, np.median(d), f' ${np.median(d):,.0f}k', va='bottom', fontsize=8.5)
ax.set_ylabel('USD thousands'); ax.grid(axis='y', alpha=.25); ax.set_title('Funded: total payouts in 3 years per passed challenge (median labelled; 485 starts with a full 3 years)', fontsize=10)
ax = fig.add_subplot(gs[2, :]); P = ['from2022', 'from2025', 'from2026']; w = .2; x = np.arange(3)
for i, (prof, m) in enumerate([(p, m) for p in ('Steady', 'Current 12') for m in ('DYNAMIC', 'FIXED')]):
    pp = summ[f'{prof} {m}']['paths']; vals = [pp[k]['net'] / 1000 for k in P]
    ax.bar(x + (i - 1.5) * w, vals, w - .02, color=COL[m], alpha=1 if prof == 'Steady' else .55, label=f'{prof} {m.lower()}')
    for xx, k in zip(x + (i - 1.5) * w, P):
        q = pp[k]; ax.text(xx, q['net'] / 1000 + 4, f"${q['net']/1000:,.0f}k\n{q['challenges']} ch / {q['funded_lost']} lost", ha='center', fontsize=7.5)
ax.set_xticks(x, ['one path from 1 Jan 2022', 'from 1 Jan 2025', 'from 1 Jan 2026'], fontsize=9); ax.set_ylabel('net USD thousands (payouts - fees)')
ax.grid(axis='y', alpha=.25); ax.legend(fontsize=8, ncol=4, frameon=False, loc='upper right'); ax.set_ylim(0, max(summ[k]['paths']['from2022']['net'] for k in summ) / 1000 * 1.2)
ax.set_title('Single account paths to 15 Dec 2026: net after fees (a new challenge after any loss)', fontsize=10)
fig.suptitle('Fixed risk ($500 = 0.5% of the starting $100k on every trade) vs dynamic risk (0.5% of the current balance, as installed) - FTMO prices, guard as installed', fontsize=12.5)
fig.tight_layout(); fig.savefig(H / 'FIXED_VS_DYNAMIC.png', dpi=100); (H / 'SUMMARY.json').write_text(json.dumps(summ, indent=1)); print(json.dumps(summ, indent=1)[:3000])
