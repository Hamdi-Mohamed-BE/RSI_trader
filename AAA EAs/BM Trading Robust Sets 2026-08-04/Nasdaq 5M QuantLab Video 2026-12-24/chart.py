import importlib.util, json, statistics
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
from datetime import datetime, timezone
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD); BD.H = H
fig, ax = plt.subplots(figsize=(11, 5.5))
for k, lab, c in (('CUR', 'Current (DI ON, 6 ATR stop, ATR trail)', '#2a6fdb'), ('CUR_DIOFF', 'Current, DI OFF', '#7fa7e8'), ('VT', 'Video trail (8 ATR, EMA120 from +0.5R)', '#d9822b'),
                  ('VC', 'Video close 15:55 NY', '#c23b22'), ('VC_DION', 'Video close + our DI', '#2e9e5b')):
    P = BD.positions(k); v = [BD.ppl(p) for p in P]; med = statistics.median([x for x in v if x and x > 0]); pts = []
    for p, x in zip(P, v):
        if p['sl'] <= 0: continue
        x = x if x and x > 0 and abs(x / med - 1) < 0.5 else med
        pts.append((max(e[0] for e in p['exits']), (p['gross'] + p['com'] + p['swap'] - 0.625 * p['vol']) / (abs(p['fill'] - p['sl']) * x * p['vol'])))
    pts.sort(); t = [datetime.fromtimestamp(a, timezone.utc) for a, _ in pts]
    ax.plot(t, np.cumsum([b for _, b in pts]), lw=2, color=c, label=lab)
ax.set_ylabel('Cumulative R'); ax.set_title('Nasdaq 5M: current vs QuantLab video versions (USTEC, MT5 Model 1, 2020-01-01 -> 2026-12-19, 0.5% fixed)')
ax.grid(alpha=0.25); ax.legend(frameon=False, fontsize=9); ax.axhline(0, color='#888', lw=0.8)
for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=130)
