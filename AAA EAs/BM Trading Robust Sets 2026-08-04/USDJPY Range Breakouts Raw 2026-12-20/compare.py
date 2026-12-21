"""G7 vs G8 side by side: cumulative R, drawdown in R, R per year (MAIN versions, native ledgers, 1R = 1% of balance at entry)."""
import gzip, json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt   # noqa: E702
H = Path(__file__).resolve().parent; R = json.loads((H / 'RESULTS.json').read_text())
COL = {'G7': '#1f5fbf', 'G8': '#d97a00', 'MERGED': '#2e9e5b'}
fig = plt.figure(figsize=(12, 10)); gs = fig.add_gridspec(3, 1, height_ratios=[3, 1.3, 1.6]); a1 = fig.add_subplot(gs[0]); a2 = fig.add_subplot(gs[1], sharex=a1); a3 = fig.add_subplot(gs[2])
yr = {}
LED = {g: sorted(json.loads(gzip.open(H / 'native' / f'nw-USDJPY-{g}_MAIN-all' / 'trades.json.gz').read()), key=lambda t: t['close_time']) for g in ('G7', 'G8')}
RR = {}
for g, T in LED.items():
    bal = 10000.0; RR[g] = []
    for t in T: RR[g].append((t['close_time'], t['net_profit'] / (0.01 * bal))); bal += t['net_profit']
RR['MERGED'] = sorted(RR['G7'] + RR['G8'])
M = json.loads((H / 'MERGED.json').read_text())
for g in ('G7', 'G8', 'MERGED'):
    cum = pk = 0.0; xs = [datetime(2019, 1, 1)]; ys = [0.0]; dds = [0.0]; y = defaultdict(float)
    for c, r in RR[g]:
        cum += r; pk = max(pk, cum); y[c[:4]] += r; xs.append(datetime.fromisoformat(c[:19])); ys.append(cum); dds.append(cum - pk)
    w = M[g]['windows']['all']; yr[g] = y; nm = 'G7 + G8 merged (1% each)' if g == 'MERGED' else g
    a1.plot(xs, ys, color=COL[g], lw=1.8, label=f"{nm}  {cum:+.1f}R  PF {w['pf']:.2f}  {w['trades']:,} trades ({w['per_month']}/month)")
    a2.plot(xs, dds, color=COL[g], lw=1.1, label=f"{nm} max closed DD {-min(dds):.1f}R")
    if g == 'MERGED':
        a1.plot(xs, [v / 2 for v in ys], color=COL[g], lw=1.3, ls='--', label=f"merged at 0.5% each  {cum / 2:+.1f}R  (DD {-min(dds) / 2:.1f}R)")
for a in (a1, a2):
    a.axvspan(datetime(2023, 12, 19), datetime(2024, 12, 19), color='#e8e8e8', zorder=0); a.axvspan(datetime(2024, 12, 19), datetime(2026, 12, 19), color='#f4f4f4', zorder=0)
    a.axhline(0, color='#333', lw=.6); a.grid(alpha=.3); a.legend(loc='upper left' if a is a1 else 'lower left', fontsize=9)
a1.set_ylabel('Cumulative R'); a2.set_ylabel('Drawdown R'); a1.text(datetime(2024, 1, 15), a1.get_ylim()[0] + 5, 'validation', fontsize=8, color='#666'); a1.text(datetime(2025, 1, 15), a1.get_ylim()[0] + 5, 'OOS', fontsize=8, color='#666')
a1.set_title('G7 vs G8 vs both merged, USDJPY, native MT5 Model 4, $10k, 1% risk, 2019-01-01 to 2026-12-19', fontsize=11)
ys_ = sorted(set(yr['G7']) | set(yr['G8'])); x = range(len(ys_))
for i, g in enumerate(('G7', 'G8', 'MERGED')):
    v = [yr[g].get(k, 0) for k in ys_]; b = a3.bar([j + (i - 1) * .27 for j in x], v, width=.25, color=COL[g], label='G7 + G8 merged' if g == 'MERGED' else g)
    for j, val in zip(x, v): a3.text(j + (i - 1) * .27, val + (2 if val >= 0 else -8), f'{val:+.0f}', ha='center', fontsize=7.5)
a3.set_xticks(list(x)); a3.set_xticklabels(ys_); a3.axhline(0, color='#333', lw=.6); a3.set_ylabel('R per year'); a3.grid(alpha=.3, axis='y'); a3.legend(fontsize=9)
fig.tight_layout(); fig.savefig(H / 'COMPARE.png', dpi=130); print('saved')
