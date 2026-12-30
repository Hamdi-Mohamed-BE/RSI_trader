import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; UTC = timezone.utc; r = json.loads((H / 'RESULTS.json').read_text())
TV, TO, TE = datetime(2023, 12, 19, tzinfo=UTC), datetime(2024, 12, 19, tzinfo=UTC), datetime(2026, 12, 19, tzinfo=UTC)
fig, axs = plt.subplots(1, 3, figsize=(23, 7.2), gridspec_kw=dict(width_ratios=[1.5, 1, 1]))
ax = axs[0]; ax.axvspan(TV, TO, color='#f2e6c9', alpha=.6); ax.axvspan(TO, TE, color='#e3ecf6', alpha=.6)
def curve(f, col, lab, lw):
    z = np.load(H / f); o = np.argsort(z['outs']); ax.plot([datetime.fromtimestamp(int(t), UTC) for t in z['outs'][o]], np.cumsum(z['R'][o]), color=col, lw=lw, label=lab)
a = r['raw']['all']; curve('RAWSTACK.npz', 'black', f"RAW stack (all 5 long): {a['trades']} trades ({a['per_month']}/mo), {a['R']:+.1f}R, win {a['win']}%, PF {a['PF']}, DD {a['DD']}R", 2.2)
cols = ['#9aa5b1', '#7f8c99', '#bdc3c7', '#95a5a6', '#2e7d4f', '#d9822b']
pick = r['pick']
for i, f in enumerate(r['finalists']):
    is_pick = pick and f['combo'] == pick['combo'] and f['exits'] == pick['exits']; al = f['all']
    lab = ('PICK: ' if is_pick else '') + f"{' + '.join(c for c in f['combo'])} | {f['exits'] if 'stop' in f['exits'] and f['exits'] != 'no stop | no target | BE off | no trail' else 'no exits'}: {al['R']:+.1f}R, PF {al['PF']}, win {al['win']}%"
    curve(f'FIN{i}.npz', '#2e7d4f' if is_pick else cols[i], lab, 2.4 if is_pick else 1.0)
ax.legend(fontsize=7.2, frameon=False, loc='upper left'); ax.grid(alpha=.25); ax.set_ylabel('cumulative R (1R = 1% move on $100k per leg)')
ax.set_title('Legs order: E1 pre-FOMC / E2 expiry day / E3 day after expiry / E4 Monday / E5 weak close\nbeige = validation 2024 (pick decided here), blue = 2025-26 (looked at once after)', fontsize=10)
ax = axs[1]; labs = ['raw stack'] + [f"F{i + 1}" for i in range(len(r['finalists']))]; x = np.arange(len(labs)); w = .38
v = [r['raw']['val']['R']] + [f['val']['R'] for f in r['finalists']]; o = [r['raw']['oos']['R']] + [f['oos']['R'] for f in r['finalists']]
ax.bar(x - w / 2, v, w, color='#d9a441', label='validation 2024 R'); ax.bar(x + w / 2, o, w, color='#1f5fa8', label='2025-26 R')
for xi, a_, b_ in zip(x, v, o): ax.text(xi - w / 2, a_ + (.3 if a_ >= 0 else -1.2), f'{a_:+.1f}', ha='center', fontsize=8); ax.text(xi + w / 2, b_ + (.3 if b_ >= 0 else -1.2), f'{b_:+.1f}', ha='center', fontsize=8)
ax.set_xticks(x, labs); ax.axhline(0, color='grey', lw=.8); ax.legend(fontsize=9, frameon=False); ax.grid(axis='y', alpha=.25); ax.set_title('Out-of-search years: raw stack vs the 6 finalists', fontsize=10)
ax = axs[2]; z = np.load(H / 'PICK.npz'); legs = sorted(set(z['leg'].tolist())); yrs = list(range(2020, 2027)); bot = np.zeros(len(yrs)); lc = ['#1f5fa8', '#c0392b', '#2e7d4f']
for c, l in zip(lc, legs):
    vals = np.array([sum(rr for t, rr, lg in zip(z['ins'], z['R'], z['leg']) if lg == l and datetime.fromtimestamp(int(t), UTC).year == y) for y in yrs])
    pos = np.where(vals > 0, vals, 0); neg = np.where(vals < 0, vals, 0); ax.bar(yrs, pos, bottom=np.where(bot > 0, bot, 0), color=c, label=f"{l} ({pick['combo'][['E1 pre-FOMC', 'E2 expiry day', 'E3 day after expiry', 'E4 Monday', 'E5 weak close'].index(l)]})")
    ax.bar(yrs, neg, color=c, alpha=.6); bot = bot + pos
ax.legend(fontsize=8.5, frameon=False); ax.grid(axis='y', alpha=.25); ax.set_title('Pick: R per year by leg', fontsize=10)
wf = r['walk_forward']; fig.suptitle(f"Event Stack optimisation: {r['combos']:,} leg combinations x 336 exit settings -> pick beat raw in 2024, but walk-forward {wf['verdict']} (p {wf['blind']['p_value']}) -> NOT qualified", fontsize=12.5)
fig.tight_layout(rect=(0, 0, 1, .94)); fig.savefig(H / 'OPTIMIZATION.png', dpi=90)
