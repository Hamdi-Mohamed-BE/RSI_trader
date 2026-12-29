"""Per calendar year, each year starting fresh at $10k, 0.5% risk (same engine / rules as study2.py), 12 vs 13 EAs (+ Nasdaq 5M); plus R per year. -> PER_YEAR.json, graphs_nas/5_PER_YEAR_12_vs_13.png"""
import gzip, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import study as S, study2 as S2  # noqa: E402
D = lambda y: int(datetime(y, 1, 1, tzinfo=timezone.utc).timestamp())  # noqa: E731
L = json.loads(gzip.open(H / 'lanes.json.gz', 'rt', encoding='utf-8').read()); SEL = json.loads((H / 'SELECTION.json').read_text()); XR = json.loads((H / 'EXTREMES_R.json').read_text())
tier = dict(SEL['tier'], **{'nasdaq-5m-candle-momentum': 0.01}); out = {}
for tag, roster, xk in (('12 EAs', SEL['chosen'], '12'), ('13 EAs (+ Nasdaq 5M)', SEL['chosen'] + ['nasdaq-5m-candle-momentum'], '13')):
    out[tag] = {}
    for y in range(2020, 2027):
        cands = sorted([c for k in roster for c in L[k] if D(y) <= c['op'] < min(D(y + 1), S.T1)], key=lambda c: c['op'])
        _, o = S2.hist(cands, tier, D(y), 'FIX05', 1.0)
        out[tag][str(y)] = dict(end=round(o[0]), pct=round((o[0] / 1e4 - 1) * 100, 1), max_eq_dd=round(o[1] * 100, 1), low_equity=round(o[2]), trades=o[4], R=XR[xk]['years'][str(y)])
    print(tag, out[tag], flush=True)
(H / 'PER_YEAR.json').write_text(json.dumps(out, indent=1, default=lambda o: o.item()))
fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 9)); yrs = [str(y) for y in range(2020, 2027)]; w = 0.38
for j, (tg, col) in enumerate(zip(out, ('#9aa5b1', '#2a6fdb'))):
    x = np.arange(len(yrs)) + (j - 0.5) * w
    for ax, f, fmt in ((a1, lambda d: d['R'], '{:+.0f}R'), (a2, lambda d: d['pct'], '{:+.0f}%')):
        v = [f(out[tg][y]) for y in yrs]; ax.bar(x, v, w, color=col, label=tg)
        for xi, vi, y in zip(x, v, yrs): ax.annotate(fmt.format(vi) + (f"\nDD {out[tg][y]['max_eq_dd']:.0f}%" if ax is a2 else ''), (xi, vi), ha='center', va='bottom', fontsize=7.5)
for ax, t, yl in ((a1, 'R per calendar year (Exness, 2026 to 19 Dec)', 'R'), (a2, 'Each year starting fresh at $10k, 0.5% risk per trade: % return and max floating DD', '% per year')):
    ax.set_xticks(np.arange(len(yrs))); ax.set_xticklabels(yrs); ax.set_title(t, loc='left', fontsize=12, fontweight='bold'); ax.set_ylabel(yl)
    ax.grid(True, axis='y', color='#e6e8eb'); ax.spines[['top', 'right']].set_visible(False); ax.legend(frameon=False, fontsize=9, loc='upper left'); ax.axhline(0, color='#6e7781', lw=0.8)
fig.tight_layout(); fig.savefig(H / 'graphs_nas' / '5_PER_YEAR_12_vs_13.png', dpi=130); plt.close(fig)
