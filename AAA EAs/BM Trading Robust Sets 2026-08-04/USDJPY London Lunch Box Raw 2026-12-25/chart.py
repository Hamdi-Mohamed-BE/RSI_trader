import importlib.util
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py'); st = importlib.util.module_from_spec(s); s.loader.exec_module(st)
fig, ax = plt.subplots(figsize=(11, 5.5))
for k, c, lab in (('MAIN', '#1f5fbf', 'MAIN (OCO, video rules)'), ('BOTH', '#8e6cc4', 'BOTH stops stay (no OCO)'), ('RND1', '#999999', 'random hour 1'), ('RND2', '#bbbbbb', 'random hour 2')):
    L = st.rows(k); x = []; y = []; e = 0.0
    for t in sorted(L, key=lambda z: z['cl']): e += t['r']; x.append(datetime.fromisoformat(t['cl'])); y.append(e)
    ax.plot(x, y, color=c, lw=2 if k == 'MAIN' else 1.2, ls='--' if k.startswith('RND') else '-', label=f"{lab}  {y[-1]:+.0f}R  ({len(L)} trades)")
for d in ('2023-12-19', '2024-12-19'): ax.axvline(datetime.fromisoformat(d), color='#bbb', lw=1, ls=':')
ax.axhline(0, color='#666', lw=0.8); ax.set_ylabel('Cumulative R (1% risk per trade)'); ax.set_title('USDJPY London lunch box (11-13 London range, out 17:00) - native MT5, Exness, 2020 -> 2026-12-19 (dev | val | OOS)')
ax.grid(alpha=.25); ax.legend(loc='upper left', frameon=False); fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=130)
