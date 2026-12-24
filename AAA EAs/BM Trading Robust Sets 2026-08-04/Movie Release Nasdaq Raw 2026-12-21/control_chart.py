"""2026-12-21 owner: "Same windows on every other date show me this one graph": the day-before -> day-after window (window.py) on every calendar date that is not a release date, in cumulative R.
Windows overlap (neighbouring dates share days), so this is a picture of the average window, not one account. Release windows drawn for comparison."""
from datetime import datetime
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; g = {'__file__': str(H / 'window.py'), '__name__': 'cc'}
src = (H / 'window.py').read_text(encoding='utf-8'); exec(compile(src[:src.index('import matplotlib')], 'window.py', 'exec'), g)
cal, rel, win, rd, x = g['cal'], g['rel'], g['win'], g['rd'], g['x']
C = [(d, w[2]) for d in cal if d not in rel for w in [win(d)] if w]; cx = [datetime(d.year, d.month, d.day) for d, _ in C]; cy = np.cumsum([v for _, v in C])
fri = [(d, v) for d, v in C if d.weekday() == 4]; fy = np.cumsum([v for _, v in fri])
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt  # noqa: E702
f, ax = plt.subplots(2, 1, figsize=(11, 8.5), sharex=True)
ax[0].plot(cx, cy, color='#777777', lw=1.6, label=f'Every other date ({len(C):,} windows): {cy[-1]:+.0f}R, {np.mean([v for _, v in C]):+.3f}%/window')
ax[0].set_title('Buy USTEC at the open the day before, sell at the close the day after, on EVERY date (windows overlap: average picture, not one account)', loc='left', fontsize=10)
ax[1].plot([datetime(d.year, d.month, d.day) for d, _ in fri], fy, color='#777777', lw=1.6, label=f'Friday dates only, not releases ({len(fri)}): {fy[-1]:+.1f}R, {np.mean([v for _, v in fri]):+.3f}%/window')
ax[1].plot([datetime(d.year, d.month, d.day) for d in rd], np.cumsum(x), color='#2a62c9', lw=2, marker='o', ms=3, label=f'Big-movie release dates ({len(x)}): {x.sum():+.1f}R, {x.mean():+.3f}%/window')
ax[1].set_title('Same window, Friday dates vs movie release dates', loc='left', fontsize=10)
for a in ax: a.set_ylabel('Cumulative R (1R = 1% move)'); a.axhline(0, color='#555', lw=.6); a.legend(frameon=False, loc='upper left'); a.grid(alpha=.25, axis='y'); [a.spines[z].set_visible(False) for z in ('top', 'right')]
f.tight_layout(); f.savefig(H / 'CONTROL_WINDOWS.png', dpi=120); print(len(C), round(cy[-1], 1), len(fri), round(fy[-1], 1))
