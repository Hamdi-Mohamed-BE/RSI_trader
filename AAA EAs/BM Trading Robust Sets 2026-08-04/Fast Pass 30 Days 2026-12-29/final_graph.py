"""Fast pass final graph: Steady installed vs stage C pick vs D2 per-EA risk pick vs best single EA, pass <=30 d and lost, by start period. -> FAST_PASS_FINAL.png"""
import json
from datetime import date
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; B = H.parent
ps = json.loads((B / 'Steady 1-Step vs 2-Step 2026-12-29/RESULTS.json').read_text())['1-Step per_start']
def seg(rows):
    out = {}
    for g, a, b in (('dev', '2022-01-01', '2023-12-15'), ('val', '2023-12-15', '2024-12-15'), ('oos', '2024-12-15', '2026-01-01'), ('all', '2022-01-01', '2026-01-01')):
        r = [x for x in rows if a <= x['start'] < b]; n = len(r)
        out[g] = dict(pass_30=round(100 * sum(x['ch'] == 'passed' and x['pass_days'] <= 30 for x in r) / n, 1), pass_60=round(100 * sum(x['ch'] == 'passed' and x['pass_days'] <= 60 for x in r) / n, 1),
                      lost=round(100 * sum(x['ch'] == 'breach' for x in r) / n, 1))
    return out
C = json.loads((H / 'RESULTS_C.json').read_text()); D = json.loads((H / 'RESULTS_D.json').read_text())
V = [('Steady as installed (0.5%)', seg(ps), '#1f5fa8'), ('Stage C pick (13 EAs, 0.5%, wider caps)', [v for k, v in C.items() if k.startswith('C2 FINAL')][0]['seg'], '#2ca02c'),
     ('D2 pick (19 EAs, risk 0.25-1.5% per EA)', D['D2 FINAL']['seg'] if 'D2 FINAL' in D else [v for k, v in D.items() if k.startswith('D2 FINAL')][0]['seg'], '#d9822b'),
     ('Best single EA (Noise Band 2.5%)', D['D1 noise-band-nasdaq 2.5% all trades']['seg'], '#d62728')]
fig, axs = plt.subplots(1, 2, figsize=(18, 6.3)); G = ['dev', 'val', 'oos', 'all']; GL = ['2022-23 starts\n(searched on)', '2024 starts\n(check)', '2025 starts\n(unseen)', 'all starts']
x = np.arange(4); w = .2
for ax, key, title in ((axs[0], 'pass_30', 'Challenge passed within 30 days (%)'), (axs[1], 'lost', 'Challenge LOST (%)')):
    for i, (lab, s, col) in enumerate(V):
        v = [s[g][key] for g in G]; ax.bar(x + (i - 1.5) * w, v, w - .02, color=col, label=lab)
        for xx, vv in zip(x + (i - 1.5) * w, v): ax.text(xx, vv + .8, f'{vv:g}', ha='center', fontsize=8)
    ax.set_xticks(x, GL); ax.set_title(title, fontsize=11); ax.grid(axis='y', alpha=.25)
axs[0].axhline(40, color='#555', ls='--', lw=1); axs[0].text(3.45, 41, 'goal 40%', fontsize=8.5, ha='right'); axs[0].legend(fontsize=8.8, frameon=False, loc='upper left')
fig.suptitle('Fast pass search (FTMO 1-Step $100k, FTMO prices, guard): can a build pass within 30 days at 40%+?', fontsize=12.5)
fig.tight_layout(); fig.savefig(H / 'FAST_PASS_FINAL.png', dpi=100)
for lab, s, _ in V: print(lab, {g: s[g] for g in G})
