"""USDJPY EAs: FTMO as before (ftm2) vs FTMO spread-repaired (ftm5) vs Exness, R per year (commission $2.5/lot/side both FTMO feeds and Exness, as compare.py). -> SPREADFIX_COMPARE.json, graphs/USDJPY_SPREADFIX.png"""
import importlib.util, json, os
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; UTC = timezone.utc; os.environ['RUNMOD'] = 'run2.py'
s = importlib.util.spec_from_file_location('cmp', H / 'compare.py'); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
ep = lambda d: datetime.fromisoformat(d).replace(tzinfo=UTC).timestamp(); A, E = ep('2020-01-01'), ep('2026-12-19')
P = dict(all=(A, E), y2021=(ep('2021-01-01'), ep('2022-01-01')), dev=(A, ep('2023-12-19')), val=(ep('2023-12-19'), ep('2024-12-19')), oos=(ep('2024-12-19'), E))
EAS = {'usdjpy-london-open-momentum': 'USDJPY London', 'usdjpy-gotobi': 'USDJPY Gotobi', 'usdjpy-breakout-nyc': 'USDJPY Breakout NYC', 'usdjpy-breakout-daily': 'USDJPY Breakout Daily'}
def src(k, feed):
    if feed == 'EXNESS': return 'native', f'{k}-EXNESS'
    if feed == 'FTMO old': return ('native-swap', k) if k in ('usdjpy-london-open-momentum', 'usdjpy-gotobi') else ('native-spfix', f'{k}-ftm2')
    return 'native-spfix', f'{k}-ftm5'
out = {}; series = {}
for k, nm in EAS.items():
    out[nm] = {}
    for feed in ('FTMO old', 'FTMO fixed', 'EXNESS'):
        folder, key = src(k, feed); C.BD.H = H; orig = C.BD.positions
        os.replace if False else None
        d0 = H / 'native'; link = H / 'native' / f'__tmp_{key}'
        r = None
        if folder == 'native': r = C.rows(key, 'USDJPY')
        else:
            import shutil; tgt = H / 'native' / f'_x_{folder}_{key}'
            if not tgt.exists(): shutil.copytree(H / folder / key, tgt)
            r = C.rows(tgt.name, 'USDJPY')
        series[(nm, feed)] = r; o = {p: C.stats(r, a, b) for p, (a, b) in P.items()}
        yrs = defaultdict(float)
        for t in r: yrs[datetime.fromtimestamp(t['op'], UTC).year] += t['R']
        o['years'] = {y: round(v, 1) for y, v in sorted(yrs.items())}; out[nm][feed] = o
    for f in out[nm]: print(nm, f, {p: {x: out[nm][f][p].get(x) for x in ('trades', 'R', 'PF', 'ddR')} for p in ('all', 'y2021')}, out[nm][f]['years'])
(H / 'SPREADFIX_COMPARE.json').write_text(json.dumps(out, indent=1, default=str))
import shutil
for p in (H / 'native').glob('_x_*'): shutil.rmtree(p)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
matplotlib.rcParams['text.parse_math'] = False
fig, axs = plt.subplots(2, 2, figsize=(19, 10)); cols = {'FTMO old': '#c0392b', 'FTMO fixed': '#1f5fa8', 'EXNESS': '#9aa4b2'}
for ax, nm in zip(axs.flat, EAS.values()):
    ax.axvspan(datetime(2021, 1, 1, tzinfo=UTC), datetime(2021, 10, 1, tzinfo=UTC), color='#f6dcd6', alpha=.6)
    for feed, c in cols.items():
        r = series[(nm, feed)]; a = out[nm][feed]['all']
        ax.plot([datetime.fromtimestamp(t['cl'], UTC) for t in r], np.cumsum([t['R'] for t in r]), color=c, lw=2 if feed == 'FTMO fixed' else 1.3,
                label=f"{feed}: {a['trades']} trades, {a['R']:+.1f}R, PF {a['PF']}, DD {a['ddR']}R | 2021 {out[nm][feed]['years'].get(2021, 0):+.1f}R")
    ax.set_title(nm, fontsize=11); ax.legend(fontsize=8.5, frameon=False, loc='upper left'); ax.grid(alpha=.25); ax.set_ylabel('cumulative R (0.5% = 1R)')
fig.suptitle('FTMO USDJPY Jan-Sep 2021 (pink): export spread was a flat 5.0 pips; repaired with FTMO\'s own hourly spread -> USDJPY EAs on FTMO prices, before vs after', fontsize=12.5)
fig.tight_layout(rect=(0, 0, 1, .95)); fig.savefig(H / 'graphs/USDJPY_SPREADFIX.png', dpi=90)
