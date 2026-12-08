"""Balance chart (cumulative R, 1R = 1% of balance at entry) for every version."""
import importlib.util, sys
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py'); st = importlib.util.module_from_spec(s); s.loader.exec_module(st)
fig, ax = plt.subplots(figsize=(11, 5.5))
for k, c in (('MAIN', '#1f6feb'), ('NOTRAIL', '#8250df'), ('NOREENTRY', '#1a7f37'), ('H24', '#bf8700'), ('PCT', '#cf222e'), ('RAND1', '#8c959f'), ('RAND2', '#afb8c1')):
    rows = st.rows_of(k); x = [datetime.fromisoformat(r['c'][:19]) for r in rows]; y = []; t = 0.0
    for r in rows: t += r['r']; y.append(t)
    ax.plot(x, y, color=c, lw=2 if k == 'MAIN' else 1.2, label=f"{k} ({y[-1]:+.0f}R, {len(rows)} trades)")
for d in (st.WINDOWS['val'][0], st.WINDOWS['oos'][0]): ax.axvline(datetime.fromisoformat(d), color='#57606a', ls='--', lw=0.8)
ax.axhline(0, color='#57606a', lw=0.6); ax.set_ylabel('Cumulative R (1R = 1% of balance)'); ax.grid(alpha=0.25)
ax.set_title('Noise Band 15M raw - USTEC M15, native Model 4, 2019-07-16 -> 2026-11-28 (dashed: validation / OOS start)')
ax.legend(fontsize=8, loc='lower left'); fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=110); print('ok')
