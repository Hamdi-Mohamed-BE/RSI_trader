"""Stage C graph: cumulative R of raw / stage A / stage B picks / stage C top finalist (failed validation) + best-per-exit-option dev vs validation R/DD."""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).parent)); import engine as E
H = Path(__file__).parent; S = json.loads((H / 'SEARCH.json').read_text()); B = json.loads((H / 'BEST_BY_OPTION.json').read_text())
L = [('Raw (08:00 vs 16:00, 1% stop)', 'ST=0|SL=P1.0|TP=0|BE=0|TT=none|TA=0', '#8a8a8a'),
     ('Stage A pick (02:00 vs 14:00, 1.5% stop, 1R trail)', 'ST=1|SL=P1.5|TP=0|BE=0|TT=R1|TA=0', '#2a78c8'),
     ('Stage B pick (same, daily-ATR trail from +0.5R)', 'ST=1|SL=P1.5|TP=0|BE=0|TT=DA1|TA=0.5', '#1f9e6e'),
     ('Stage C best dev (FAILED validation)', 'ST=6|SL=A0.5|TP=3|BE=1|TT=E60_50|TA=1', '#d4572a')]
D = E.Data(); fig, ax = plt.subplots(2, 1, figsize=(13, 10), gridspec_kw=dict(height_ratios=[3, 2]))
for x0, x1, c, t in (('2020-01-01', '2023-12-29', '#f2f2f2', 'development'), ('2023-12-29', '2024-12-29', '#fff4d6', 'validation'), ('2024-12-29', '2026-12-29', '#e3f1ff', 'out of sample')):
    a, b = (datetime.fromisoformat(v) for v in (x0, x1)); ax[0].axvspan(a, b, color=c, zorder=0); ax[0].text(a, 0.98, ' ' + t, transform=ax[0].get_xaxis_transform(), va='top', fontsize=9, color='#555')
g = {}
for name, k, col in L:
    c = dict(kv.split('=') for kv in k.split('|')); c = {kk: (int(v) if kk == 'ST' else v) for kk, v in c.items()}
    c = {kk: next(x for x in E.SPACE[kk] if str(x) == str(v)) for kk, v in c.items()}
    tr = E.run(D, c); o = np.argsort(tr['op']); op = tr['op'][o]; r = np.cumsum(tr['r'][o])
    s = S[k]['all']; ax[0].plot([datetime.fromtimestamp(t, timezone.utc) for t in op], r, color=col, lw=2, label=f"{name}: {s['trades']} trades, {s['R']:+.1f}R, PF {s['PF']:.2f}, DD {s['DD']:.1f}R")
    g[name] = dict(key=k, **{w: S[k][w] for w in ('dev', 'val', 'oos', 'all')})
ax[0].axhline(0, color='#999', lw=0.8); ax[0].set_ylabel('cumulative R (engine, FTMO gold + 2021 Dukascopy)'); ax[0].legend(loc='upper left', fontsize=9, bbox_to_anchor=(0, 0.93)); ax[0].set_title('Gold NightFollow optimisation: raw vs picks, 2020 to 2026'); ax[0].grid(alpha=0.25)
names = [n for n in B]; x = np.arange(len(names)); dv = [B[n]['dev']['RDD'] for n in names]; vv = [B[n]['val']['RDD'] for n in names]
ax[1].bar(x - 0.2, dv, 0.4, color='#9aa6b2', label='development R/DD'); ax[1].bar(x + 0.2, vv, 0.4, color=['#1f9e6e' if v >= S[L[0][1]]['val']['RDD'] else '#d4572a' for v in vv], label='validation 2024 R/DD (green = beats raw)')
ax[1].axhline(S[L[0][1]]['val']['RDD'], color='#555', ls='--', lw=1, label=f"raw validation R/DD {S[L[0][1]]['val']['RDD']:.2f}"); ax[1].axhline(0, color='#999', lw=0.8)
ax[1].set_xticks(x); ax[1].set_xticklabels([n.replace('=', '\n') for n in names], fontsize=8); ax[1].set_title('Best development setting for each exit option, and how it did in validation'); ax[1].legend(fontsize=8); ax[1].grid(alpha=0.25, axis='y')
fig.tight_layout(); fig.savefig(H / 'OPTIMIZATION_C.png', dpi=110); (H / 'GRAPH_C.json').write_text(json.dumps(g, indent=1)); print('ok')
