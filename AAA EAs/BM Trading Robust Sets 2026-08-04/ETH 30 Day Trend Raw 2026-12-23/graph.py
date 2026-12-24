import sys, json, datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import study as S
fig, ax = plt.subplots(figsize=(11, 5.5))
for k, c in (('MAIN', '#2a6fdb'), ('LF', '#1f9e6e'), ('RND1', '#999999'), ('RND2', '#c9c9c9')):
    rows = S.rows_of(k); x = [datetime.datetime.fromisoformat(r['c'][:19]) for r in rows]; y = []; s = 0
    for r in rows: s += r['r']; y.append(s)
    ax.step(x, y, where='post', color=c, lw=2 if k in ('MAIN', 'LF') else 1.2, label={'MAIN': 'Long/short (his rule)', 'LF': 'Long/flat', 'RND1': 'Random long/flat seed 1', 'RND2': 'Random long/flat seed 2'}[k])
ax.axhline(0, color='#555', lw=0.6); ax.set_ylabel('Cumulative R (1R = 1% of balance at entry)'); ax.set_title('ETH 30-day trend, Exness ETHUSD, native MT5, from 2020')
ax.grid(alpha=0.25); ax.legend(frameon=False); fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=130)
