"""Balance charts: % of the $10k start (native net, compounding) for the VWAP and ORB groups."""
import importlib.util
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py'); st = importlib.util.module_from_spec(s); s.loader.exec_module(st)
G = [('E2 VWAP Trend', {'VWAP': '#1f6feb', 'VWAP5': '#8250df', 'VRAND1': '#8c959f', 'VRAND2': '#afb8c1'}),
     ('E3 5-minute ORB', {'ORB': '#1f6feb', 'ORBX': '#bf8700', 'ORAND1': '#8c959f', 'ORAND2': '#afb8c1'})]
fig, axs = plt.subplots(2, 1, figsize=(11, 9))
for ax, (name, C) in zip(axs, G):
    for k, col in C.items():
        rows = st.rows_of(k); x = [datetime.fromisoformat(r['c'][:19]) for r in rows]; y = []; b = st.DEP
        for r in rows: b += r['net']; y.append(b)
        ax.plot(x, y, color=col, lw=2 if k in ('VWAP', 'ORB') else 1.2, label=f"{k} (${y[-1]:,.0f}, {len(rows)} trades)")
    for d in (st.WINDOWS['val'][0], st.WINDOWS['oos'][0]): ax.axvline(datetime.fromisoformat(d), color='#57606a', ls='--', lw=0.8)
    ax.axhline(st.DEP, color='#57606a', lw=0.6); ax.set_ylabel('Balance ($10k start)'); ax.grid(alpha=0.25); ax.legend(fontsize=8, loc='upper left')
    ax.set_title(f'{name} (paper rules) raw - USTEC M1, native Model 4, 2019-07-16 -> 2026-11-28 (dashed: validation / OOS start)')
fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=105); print('ok')
