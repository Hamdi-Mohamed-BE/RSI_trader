"""Owner 2026-12-29 chose dynamic 1-3% (DDL: 3% at the closed-balance peak -> 1% at 15% below it) for the 13-EA Live profile (+ Nasdaq 5M). Each calendar year starts fresh at $10k
(same engine / rules as study2.py: 9% open-risk cap, -6% daily entry stop, $2,500 max risk per trade). Per-year %, DD, and best / worst month, week, day, trade (%, $ and R).
-> PER_YEAR_DDL.json, graphs_nas_ddl/5_PER_YEAR.png"""
import gzip, json, sys
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import study as S, study2 as S2  # noqa: E402
UTC = timezone.utc; D = lambda y: int(datetime(y, 1, 1, tzinfo=UTC).timestamp()); dt = lambda t: datetime.fromtimestamp(int(t), UTC)  # noqa: E731
K = {'month': lambda d: d.strftime('%Y-%m'), 'week': lambda d: (d - timedelta(days=d.weekday())).strftime('week of %Y-%m-%d'), 'day': lambda d: d.strftime('%Y-%m-%d %a')}
L = json.loads(gzip.open(H / 'lanes.json.gz', 'rt', encoding='utf-8').read()); SEL = json.loads((H / 'SELECTION.json').read_text())
roster = SEL['chosen'] + ['nasdaq-5m-candle-momentum']; tier = dict(SEL['tier'], **{'nasdaq-5m-candle-momentum': 0.01})
years = {}; per = {k: {} for k in K}; trades = []
for y in range(2020, 2027):
    cands = sorted([c for k in roster for c in L[k] if D(y) <= c['op'] < min(D(y + 1), S.T1)], key=lambda c: c['op'])
    cs, o = S2.hist(cands, tier, D(y), 'DDL', 1.0, record=True); rt, rb = o[7], o[8]
    pnl = [(p, c) for p, c in zip(o[10], cs) if p != 0]; w = [p for p, _ in pnl]
    years[str(y)] = dict(end=round(o[0]), pct=round((o[0] / 1e4 - 1) * 100, 1), max_eq_dd=round(o[1] * 100, 1), max_bal_dd=round(o[3] * 100, 1), low_equity=round(o[2]), trades=len(w),
                         per_month=round(len(w) / (12 if y < 2026 else 11.6), 1), win=round(np.mean([p > 0 for p in w]) * 100, 1), PF=round(sum(p for p in w if p > 0) / -sum(p for p in w if p < 0), 2),
                         R=round(sum(S.R(c) for _, c in pnl), 1))
    for key, f in K.items():
        prev, lab, last = 10000.0, None, None
        for t, b in zip(rt, rb):
            k = f(dt(t))
            if k != lab:
                if lab is not None and last != prev: per[key][lab] = (prev, last)
                if lab is not None: prev = last
                lab = k
            last = b
        if last != prev: per[key][lab] = (prev, last)
    for p, c in pnl: trades.append(dict(usd=round(float(p)), pct_of_balance=None, R=round(S.R(c), 2), ea=c['ea'], symbol=c['symbol'], side=c['side'], opened=dt(c['op']).strftime('%Y-%m-%d %H:%M')))
    print(y, years[str(y)], flush=True)
out = dict(years=years)
for key, P in per.items():
    v = {k: dict(start=round(a), end=round(b), usd=round(b - a), pct=round((b / a - 1) * 100, 2)) for k, (a, b) in P.items()}; s = sorted(v.items(), key=lambda kv: kv[1]['pct'])
    out[key] = dict(best=dict(period=s[-1][0], **s[-1][1]), worst=dict(period=s[0][0], **s[0][1]), positive=round(sum(x['pct'] > 0 for x in v.values()) / len(v), 3), n=len(v))
tr = sorted(trades, key=lambda x: x['R']); out['trade'] = dict(best_R=tr[-1], worst_R=tr[0])
yr = sorted(years.items(), key=lambda kv: kv[1]['pct']); out['year'] = dict(best=dict(period=yr[-1][0], **yr[-1][1]), worst=dict(period=yr[0][0], **yr[0][1]))
(H / 'PER_YEAR_DDL.json').write_text(json.dumps(out, indent=1, default=lambda o: o.item()))
print(json.dumps({k: v for k, v in out.items() if k != 'years'}, indent=1))
G = H / 'graphs_nas_ddl'; G.mkdir(exist_ok=True); fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 9)); ys = list(years)
a1.bar(ys, [years[y]['R'] for y in ys], color='#2a6fdb', width=0.6)
for i, y in enumerate(ys): a1.annotate(f"{years[y]['R']:+.0f}R\n{years[y]['trades']} trades", (i, years[y]['R']), ha='center', va='bottom', fontsize=8)
a2.bar(ys, [years[y]['pct'] for y in ys], color='#c0392b', width=0.6)
for i, y in enumerate(ys): a2.annotate(f"{years[y]['pct']:+.0f}%\nDD {years[y]['max_eq_dd']:.0f}%\nlow ${years[y]['low_equity']:,}", (i, years[y]['pct']), ha='center', va='bottom', fontsize=8)
for ax, t, yl in ((a1, 'Live profile (13 EAs) - R per calendar year (Exness, 2026 to 19 Dec)', 'R'),
                  (a2, 'Dynamic 1-3% (DDL): each year starting fresh at $10k - % return, max floating DD, lowest equity', '% per year')):
    ax.set_title(t, loc='left', fontsize=12, fontweight='bold'); ax.set_ylabel(yl); ax.grid(True, axis='y', color='#e6e8eb'); ax.spines[['top', 'right']].set_visible(False)
    ax.margins(y=0.18)
fig.tight_layout(); fig.savefig(G / '5_PER_YEAR.png', dpi=130); plt.close(fig)
