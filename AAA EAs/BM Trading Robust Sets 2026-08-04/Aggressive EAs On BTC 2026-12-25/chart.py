"""Cumulative R on BTCUSD for the 4 raw-screen survivors (+ Morning Momentum for reference) -> BALANCE.png"""
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from datetime import datetime, timezone
H = Path(__file__).resolve().parent
src = (H / 'analyze.py').read_text(encoding='utf-8'); src = src[:src.index('out = {}')]
g = {'__file__': str(H / 'analyze.py')}; exec(compile(src, 'analyze', 'exec'), g)
EAS = [('nasdaq-efficiency-breakout', 'Nasdaq Efficiency Breakout'), ('noise-band-nasdaq', 'Noise Band'), ('overnight-bias-orb', 'Overnight Bias ORB'), ('gold-breakout-ql', 'Gold Breakout QL'), ('morning-momentum', 'Morning Momentum (75-pt stop, not valid on BTC)')]
COL = ['#2a6fdb', '#1b9e77', '#d95f02', '#7570b3', '#9a9a9a']
fig, ax = plt.subplots(figsize=(11, 5.5))
for (k, lab), c in zip(EAS, COL):
    r = sorted(g['rows']('BTCUSD', k)); x = [datetime.fromtimestamp(q[0], timezone.utc) for q in r]; y = []; s = 0
    for q in r: s += q[2]; y.append(s)
    ax.plot(x, y, color=c, lw=2 if 'Morning' not in lab else 1.2, ls='-' if 'Morning' not in lab else '--', label=f'{lab}  {s:+.1f}R  ({len(r)} trades)')
for d in ('2023-12-24', '2024-12-24'): ax.axvline(datetime.fromisoformat(d), color='#bbb', lw=1, ls=':')
ax.text(datetime(2021, 6, 1), ax.get_ylim()[1] * 0.93, 'development', color='#888'); ax.text(datetime(2024, 3, 1), ax.get_ylim()[1] * 0.93, 'validation', color='#888'); ax.text(datetime(2025, 6, 1), ax.get_ylim()[1] * 0.93, 'out of sample', color='#888')
ax.axhline(0, color='#666', lw=0.8); ax.set_ylabel('cumulative R'); ax.set_title('Aggressive EAs unchanged on BTCUSD - native MT5 Model 1, 2020-01-01 -> 2026-12-24')
for s in ('top', 'right'): ax.spines[s].set_visible(False)
ax.grid(axis='y', color='#eee'); ax.legend(frameon=False, fontsize=9, loc='upper left', bbox_to_anchor=(0, 0.9)); fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=130)
print('ok')
