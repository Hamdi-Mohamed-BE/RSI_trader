"""Owner 2026-12-29: $10k Live profile (13 EAs, dynamic 1-3% DDL, same engine / rules as study2.py) for 2026 only: 2026-01-01 -> 2026-12-19 (last Exness data).
Monthly table + per-EA + graph. -> RUN2026.json, graphs_nas_ddl/6_RUN_2026.png"""
import gzip, json, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg'); matplotlib.rcParams['text.parse_math'] = False
import matplotlib.pyplot as plt  # noqa: E402
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import study as S, study2 as S2  # noqa: E402
UTC = timezone.utc; dt = lambda t: datetime.fromtimestamp(int(t), UTC); T26 = int(datetime(2026, 1, 1, tzinfo=UTC).timestamp())  # noqa: E731
L = json.loads(gzip.open(H / 'lanes.json.gz', 'rt', encoding='utf-8').read()); SEL = json.loads((H / 'SELECTION.json').read_text())
roster = SEL['chosen'] + ['nasdaq-5m-candle-momentum']; tier = dict(SEL['tier'], **{'nasdaq-5m-candle-momentum': 0.01})
cands = sorted([c for k in roster for c in L[k] if T26 <= c['op'] < S.T1], key=lambda c: c['op']); out = {}
for sc in ('DDL', 'FIX1', 'FIX05'):
    cs, o = S2.hist(cands, tier, T26, sc, 1.0, record=True); rt, rb, re = o[7], o[8], o[9]
    pnl = [(p, c) for p, c in zip(o[10], cs) if p != 0]; w = [p for p, _ in pnl]
    mon = defaultdict(lambda: [None, None, 0, 0.0]); prev = 10000.0
    for t, b in zip(rt, rb):
        m = dt(t).strftime('%Y-%m'); mon[m][1] = b
    months = {}; p0 = 10000.0
    for m in sorted(mon):
        e = mon[m][1]; tr = [(p, c) for p, c in pnl if dt(c['cl'] or c['op']).strftime('%Y-%m') == m]
        months[m] = dict(start=round(p0), end=round(e), pct=round((e / p0 - 1) * 100, 1), trades=len(tr), R=round(sum(S.R(c) for _, c in tr), 1)); p0 = e
    ea = defaultdict(lambda: [0, 0.0, 0.0, 0, 0.0])
    for p, c in pnl:
        q = ea[c['ea']]; q[0] += 1; q[1] += p; q[2] += S.R(c); q[3] += p > 0; q[4] += p if p < 0 else 0
    out[sc] = dict(final=round(o[0]), pct=round((o[0] / 1e4 - 1) * 100, 1), max_eq_dd=round(o[1] * 100, 1), max_bal_dd=round(o[3] * 100, 1), low_equity=round(o[2]),
                   trades=len(w), per_month=round(len(w) / 11.6, 1), per_day=round(len(w) / (11.6 * 21.74), 2), win=round(np.mean([p > 0 for p in w]) * 100, 1),
                   PF=round(sum(p for p in w if p > 0) / -sum(p for p in w if p < 0), 2), R=round(sum(S.R(c) for _, c in pnl), 1), months=months,
                   per_ea={k: dict(trades=v[0], usd=round(v[1]), R=round(v[2], 1), win=round(v[3] / v[0] * 100), PF=round((v[1] - v[4]) / -v[4], 2) if v[4] else None)
                           for k, v in sorted(ea.items(), key=lambda kv: -kv[1][1])})
    out[sc]['_curve'] = (rt, rb, re)
    print(sc, {k: v for k, v in out[sc].items() if k not in ('months', 'per_ea', '_curve')}, flush=True)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(13, 8), sharex=True, gridspec_kw=dict(height_ratios=[3, 1]))
for sc, col, lw in (('DDL', '#c0392b', 2.2), ('FIX1', '#e07a1f', 1.0), ('FIX05', '#2a6fdb', 1.0)):
    rt, rb, re = out[sc].pop('_curve'); x = [dt(v) for v in rt]; lab = {'DDL': 'LIVE PROFILE dynamic 1-3%', 'FIX1': 'fixed 1%', 'FIX05': 'fixed 0.5%'}[sc]
    a1.plot(x, re, color=col, lw=lw, label=f"{lab}: ${out[sc]['final']:,} ({out[sc]['pct']:+.0f}%), max DD {out[sc]['max_eq_dd']}%, low ${out[sc]['low_equity']:,}")
    pk = np.maximum.accumulate(re); a2.plot(x, (re / pk - 1) * 100, color=col, lw=lw * 0.7)
a1.axhline(10000, color='#6e7781', lw=0.8); a1.legend(frameon=False, fontsize=9, loc='upper left'); a1.set_ylabel('$ floating equity')
a1.set_title(f"Live profile (13 EAs) - $10k on 1 Jan 2026 -> 19 Dec 2026 (Exness), {out['DDL']['trades']} trades, {out['DDL']['R']:+.0f}R", loc='left', fontsize=12, fontweight='bold')
a2.set_title('Drawdown from equity peak (%)', loc='left', fontsize=11, fontweight='bold')
for a in (a1, a2): a.grid(True, color='#e6e8eb'); a.spines[['top', 'right']].set_visible(False)
fig.tight_layout(); fig.savefig(H / 'graphs_nas_ddl' / '6_RUN_2026.png', dpi=130); plt.close(fig)
(H / 'RUN2026.json').write_text(json.dumps(out, indent=1, default=lambda o: o.item()))
d = out['DDL']
for m, v in d['months'].items(): print(m, v)
for k, v in d['per_ea'].items(): print(k, v)
