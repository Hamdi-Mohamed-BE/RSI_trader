"""LEDGERS_*.npz + GATES_*.json -> OPTIMIZATION.png"""
import json
from datetime import datetime, timezone
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; UTC = timezone.utc
TR = [('GOLD', 'Gold Range Breakout (FTMO gold, 2021 Dukascopy)'), ('NQ_A', 'NQ pre-market box - plain'), ('NQ_B', 'NQ pre-market box - 15m trend')]
COL = {'raw': '#1f5fa8', 'finalist1': '#d62728', 'finalist2': '#ff9896', 'finalist3': '#f4a582', 'B2 deployed': '#2ca02c'}
fig, axs = plt.subplots(3, 1, figsize=(16, 15))
for ax, (tr, title) in zip(axs, TR):
    G = json.loads((H / f'GATES_{tr}.json').read_text()); L = np.load(H / f'LEDGERS_{tr}.npz')
    for nm in L.files:
        a = L[nm]
        if not len(a): continue
        t = [datetime.fromtimestamp(x, UTC) for x in a[:, 0]]; w = G['versions'][nm]['windows']
        lab = f"{nm}: all {w['all']['R']:+.1f}R PF {w['all']['PF']} ({w['all']['trades']} tr, {w['all']['per_month']}/mo) | dev {w['dev']['R']:+.1f} | val {w['val']['R']:+.1f} | OOS {w['oos']['R']:+.1f}"
        ax.plot(t, np.cumsum(a[:, 1]), color=COL.get(nm, '#888'), lw=2.2 if nm in ('raw', 'B2 deployed') else 1.4, label=lab)
    for a_, b_, c_ in (('2023-12-19', '2024-12-19', '#fff3cd'), ('2024-12-19', '2026-12-19', '#e8f4ea')):
        ax.axvspan(datetime.fromisoformat(a_), datetime.fromisoformat(b_), color=c_, alpha=.7, zorder=0)
    wf = G['walk_forward']
    ax.set_title(f"{title}: {G['verdict'].replace('_', ' ')} ({G['configs_tested']:,} settings). Yellow = validation 2024, green = OOS 2025-26. Walk-forward {wf['verdict']} (p {wf['blind']['p_value']})", fontsize=10.5)
    ax.legend(fontsize=8.2, frameon=False, loc='upper left'); ax.grid(alpha=.25); ax.set_ylabel('cumulative R')
fig.suptitle('Full optimisation (pass A structure/timing + pass B full exit grid), FTMO prices 2020 -> 2026-12-19: raw vs the 3 best development settings', fontsize=12.5)
fig.tight_layout(); fig.savefig(H / 'OPTIMIZATION.png', dpi=100); print('ok')
