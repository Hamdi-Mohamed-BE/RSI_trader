"""2026-12-21 owner: "show me all usdjpy graphs": the four USDJPY EAs in cumulative R from 2020-01-01 (native MT5 ledgers, Exness, after costs). 1R = risk % of the balance at entry (as compare.py)."""
import gzip, json
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt  # noqa: E702
H = Path(__file__).resolve().parent; S = H.parent / 'Best 1-Step 13 Since 2019 2026-12-15/native'
L = [('USDJPY London (in the profile)', S / 'usdjpy-london-open-momentum', 100000., .005, '#2a62c9'), ('USDJPY Gotobi (in the profile)', S / 'usdjpy-gotobi', 100000., .005, '#d97a00'),
     ('G7 Range Breakout NYC (idea)', H / 'native/nw-USDJPY-G7_MAIN-all', 10000., .01, '#2e9e5b'), ('G8 Daily Range Breakout (idea)', H / 'native/nw-USDJPY-G8_MAIN-all', 10000., .01, '#8a5bc4')]
fig, ax = plt.subplots(4, 1, figsize=(11, 12), sharex=True); out = {}
for a, (n, p, dep, risk, col) in zip(ax, L):
    T = sorted(json.load(gzip.open(p / 'trades.json.gz')), key=lambda t: t['close_time']); bal = dep; r = []
    for t in T:
        r.append((t['open_time'], t['close_time'], t['net_profit'] / (risk * bal))); bal += t['net_profit']
    r = [x for x in r if x[0] >= '2020-01-01']; xs = [datetime(2020, 1, 1)]; ys = [0.]; pk = dd = 0.
    for _, c, v in r: xs.append(datetime.fromisoformat(c[:19])); ys.append(ys[-1] + v); pk = max(pk, ys[-1]); dd = max(dd, pk - ys[-1])
    g = sum(v for *_, v in r if v > 0); l = -sum(v for *_, v in r if v < 0); d = (xs[-1] - xs[0]).days; y = {}
    for _, c, v in r: y[c[:4]] = y.get(c[:4], 0) + v
    out[n] = dict(trades=len(r), per_month=round(len(r) / d * 30.4375, 1), per_day=round(len(r) / (d * 5 / 7), 2), total_r=round(ys[-1], 1), pf=round(g / l, 2), win=round(100 * sum(v > 0 for *_, v in r) / len(r), 1), dd=round(dd, 1), last=str(xs[-1])[:10], years={k: round(v, 1) for k, v in y.items()})
    a.plot(xs, ys, color=col, lw=1.8); a.axhline(0, color='#555', lw=.6); a.grid(alpha=.25); [a.spines[s].set_visible(False) for s in ('top', 'right')]
    a.set_title(f"{n}:  {ys[-1]:+.1f}R,  PF {g / l:.2f},  {len(r):,} trades,  worst drop {dd:.1f}R", loc='left', fontsize=11); a.set_ylabel('Cumulative R')
fig.suptitle('All USDJPY EAs, native MT5, after costs, 2020 to Dec 2026 (each graph has its own scale)', x=.01, ha='left', fontsize=12); fig.tight_layout(); fig.savefig(H / 'ALL_USDJPY.png', dpi=120)
(H / 'ALL_USDJPY.json').write_text(json.dumps(out, indent=1)); [print(k, v) for k, v in out.items()]
