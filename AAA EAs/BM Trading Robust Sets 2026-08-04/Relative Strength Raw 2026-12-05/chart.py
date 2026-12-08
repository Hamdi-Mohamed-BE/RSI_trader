"""Balance charts (cumulative R, 1R = 1% of balance risked to the stop)."""
import importlib.util
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py'); st = importlib.util.module_from_spec(s); s.loader.exec_module(st)
C = {'MAIN': '#1f6feb', 'LONG': '#1a7f37', 'SHORT': '#cf222e', 'Z10': '#bf8700', 'Z15': '#8250df', 'NOBETA': '#0a3069', 'OWNMOVE': '#fb8500', 'RAND1': '#8c959f', 'RAND2': '#afb8c1'}
fig, axs = plt.subplots(1, 1, figsize=(11, 6)); axs = [axs]
for ax, sym in zip(axs, st.CASES):
    for k in st.CASES[sym]:
        rows = st.rows_of(k, sym=sym); x = [datetime.fromisoformat(r['c'][:19]) for r in rows]; y = []; t = 0.0
        for r in rows: t += r['r']; y.append(t)
        ax.plot(x, y, color=C[k], lw=2 if k == 'MAIN' else 1.2, label=f"{k} ({y[-1]:+.0f}R, {len(rows)} trades)")
    for d in (st.WINDOWS['val'][0], st.WINDOWS['oos'][0]): ax.axvline(datetime.fromisoformat(d), color='#57606a', ls='--', lw=0.8)
    ax.axhline(0, color='#57606a', lw=0.6); ax.set_ylabel('Cumulative R (1R = 1% of balance to the stop)'); ax.grid(alpha=0.25); ax.legend(fontsize=8, loc='upper left')
    ax.set_title(f'Relative Strength raw - {sym} vs US500 M1, native Model 4, 2019-07-16 -> 2026-11-28 (dashed: validation / OOS start)')
fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=105); print('ok')
