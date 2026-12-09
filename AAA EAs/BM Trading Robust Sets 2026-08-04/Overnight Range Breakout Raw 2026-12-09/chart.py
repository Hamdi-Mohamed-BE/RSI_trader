"""Balance chart ($10k start, native net) for every version."""
import importlib.util
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py'); st = importlib.util.module_from_spec(s); s.loader.exec_module(st)
C = {'MAIN': '#1f6feb', 'LONG': '#1a7f37', 'M1': '#8250df', 'RAND1': '#8c959f', 'RAND2': '#afb8c1', 'EXNESS': '#bf8700'}
fig, ax = plt.subplots(figsize=(11, 5.5))
for k, col in C.items():
    try: rows = st.rows_of(k)
    except FileNotFoundError: continue
    x = [datetime.fromisoformat(r['c'][:19]) for r in rows]; y = []; b = st.DEP
    for r in rows: b += r['net']; y.append(b)
    ax.plot(x, y, color=col, lw=2 if k == 'MAIN' else 1.2, label=f"{k} (${y[-1]:,.0f}, {len(rows)} trades)")
for d in (st.WINDOWS['val'][0], st.WINDOWS['oos'][0]): ax.axvline(datetime.fromisoformat(d), color='#57606a', ls='--', lw=0.8)
ax.axhline(st.DEP, color='#57606a', lw=0.6); ax.set_ylabel('Balance ($10k start, 1% risk)'); ax.grid(alpha=0.25); ax.legend(fontsize=8, loc='upper left')
ax.set_title('Overnight Range Breakout (Conti) raw - FTMO US100 M1 (Model 1) + Exness USTEC, 2021-06 -> 2026-11 (dashed: validation / OOS start)')
fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=105); print('ok')
