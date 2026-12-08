"""Balance chart (cumulative R, 1R = 1% of balance at entry = the initial stop): USTEC versions + controls, and US500 / US30 MAIN."""
import importlib.util
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py'); st = importlib.util.module_from_spec(s); s.loader.exec_module(st)
C = {('USTEC', 'MAIN'): '#1f6feb', ('USTEC', 'EXIT'): '#8250df', ('USTEC', 'RAND1'): '#8c959f', ('USTEC', 'RAND2'): '#afb8c1', ('US500', 'MAIN'): '#1a7f37', ('US30', 'MAIN'): '#bf8700'}
fig, axs = plt.subplots(2, 1, figsize=(11, 9))
for ax, group in zip(axs, ([('USTEC', k) for k in st.CASES['USTEC']], [('USTEC', 'MAIN'), ('US500', 'MAIN'), ('US30', 'MAIN')])):
    for sym, k in group:
        rows = st.rows_of(k, sym=sym); x = [datetime.fromisoformat(r['c'][:19]) for r in rows]; y = []; t = 0.0
        for r in rows: t += r['r']; y.append(t)
        ax.plot(x, y, color=C[(sym, k)], lw=2 if k == 'MAIN' else 1.2, label=f"{sym} {k} ({y[-1]:+.0f}R, {len(rows)} trades)")
    for d in (st.WINDOWS['val'][0], st.WINDOWS['oos'][0]): ax.axvline(datetime.fromisoformat(d), color='#57606a', ls='--', lw=0.8)
    ax.axhline(0, color='#57606a', lw=0.6); ax.set_ylabel('Cumulative R (1R = 1% of balance)'); ax.grid(alpha=0.25); ax.legend(fontsize=8, loc='upper left')
axs[0].set_title('Viewer Nasdaq day trade raw - USTEC M5, native Model 4, 2019-07-16 -> 2026-11-28 (dashed: validation / OOS start)')
axs[1].set_title('Same rules on US500 and US30 (MAIN)')
fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=105); print('ok')
