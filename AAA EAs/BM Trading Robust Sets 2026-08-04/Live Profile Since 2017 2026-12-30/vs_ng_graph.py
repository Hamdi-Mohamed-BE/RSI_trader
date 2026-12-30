"""No-guard Live Profile vs Best Plus 16 summary graph (VS_PLUS16_NOGUARD.json + VS_PLUS16_DDL_NOGUARD.json) -> graphs/VS_PLUS16_NOGUARD.png"""
import gzip, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; A = json.loads((H / 'VS_PLUS16_NOGUARD.json').read_text()); Dd = json.loads((H / 'VS_PLUS16_DDL_NOGUARD.json').read_text()); UTC = timezone.utc
L = json.loads(gzip.open(H.parent / 'Live Profile 10K 2026-12-29/lanes.json.gz', 'rt', encoding='utf-8').read()); sys.path.insert(0, str(H.parent / 'Live Profile 10K 2026-12-29')); import lanes as LN
C = ['#1f5fa8', '#d9822b']; fig, axs = plt.subplots(1, 3, figsize=(21, 6.4))
for i, (t, o) in enumerate(A.items()):
    cs = sorted([c for k in o['roster'] for c in L[k] if c['op'] >= datetime(2020, 1, 1, tzinfo=UTC).timestamp() and c['op'] < datetime(2026, 12, 19, tzinfo=UTC).timestamp()], key=lambda c: c['cl'] or c['op'])
    s = o['R_2020']; axs[0].plot([datetime.fromtimestamp(c['cl'] or c['op'], UTC) for c in cs], np.cumsum([LN.BD.R(c) for c in cs]), color=C[i], lw=2,
                                 label=f"{t}: {s['R']:+.0f}R, {s['trades']:,} trades ({s['per_month']:.0f}/mo, {s['per_day']:.1f}/day), win {100 * s['win']:.1f}%, PF {s['PF']}, max DD {s['maxDD_R']}R")
    yrs = [str(y) for y in range(2020, 2027)]; x = np.arange(7); axs[1].bar(x + (i - .5) * .4, [o['years'][y] for y in yrs], .38, color=C[i], label=t)
    labs = ['1% from 2020', '1% from 2024', 'ladder from 2020', 'ladder from 2024', 'MC 3y p95\n1%', 'MC 3y p95\nladder', 'MC STRESS p95\nladder']
    q = Dd[t]; v = [o['history']['from_2020']['max_eq_dd'], o['history']['from_2024']['max_eq_dd'], q['history']['from_2020']['max_eq_dd'], q['history']['from_2024']['max_eq_dd'],
                    100 * o['mc']['BASE']['dd_p95'], 100 * q['mc']['BASE']['dd_p95'], 100 * q['mc']['STRESS']['dd_p95']]
    xx = np.arange(7) + (i - .5) * .4; axs[2].bar(xx, v, .38, color=C[i], label=t)
    for a, b in zip(xx, v): axs[2].text(a, b + .8, f'{b:.0f}', ha='center', fontsize=8.5)
axs[0].set_title('Cumulative R, Exness prices 2020 -> 19 Dec 2026 (no guard, every signal taken)', fontsize=10.5); axs[0].legend(fontsize=8.3, frameon=False, loc='upper left')
axs[1].set_xticks(np.arange(7), [str(y) for y in range(2020, 2027)]); axs[1].set_title('R per year (2026 to 19 Dec)', fontsize=10.5); axs[1].legend(fontsize=9, frameon=False)
axs[2].set_xticks(np.arange(7), labs, fontsize=8.3); axs[2].set_title('Biggest equity drop % (incl. open trades), compounding', fontsize=10.5); axs[2].legend(fontsize=9, frameon=False)
for a in axs: a.grid(axis='y', alpha=.25)
fig.suptitle('Live Profile (13 EAs) vs Best Plus 16 (15 charts) - NO guard, no account caps, Exness prices', fontsize=13); fig.tight_layout(); fig.savefig(H / 'graphs' / 'VS_PLUS16_NOGUARD.png', dpi=95)
