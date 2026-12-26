"""Owner 2026-12-26: Gold Band Wave vs Gold Breakout QL (installed Together version, Gold Breakout Sides 2026-12-10 native TOG-all), both native MT5 Model 4 XAUUSD, 1% of balance,
from 2020-01-01 (GBW trades to 2026-11-06, GBQL to 2026-12-09; common window to 2026-11-06 also reported). R = net / (1% of balance before the trade). -> VS_GBQL.json, VS_GBQL.png"""
import gzip, json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent; B = H.parent
SRC = {'Gold Band Wave': H / 'native/nw-XAUUSD-GBW-all/trades.json.gz', 'Gold Breakout QL (Together)': B / 'Gold Breakout Sides 2026-12-10/native/nw-XAUUSD-TOG-all/trades.json.gz'}
def rows(p):
    T = sorted(json.loads(gzip.open(p).read()), key=lambda t: t['close_time']); bal = None; out = []
    for t in T:
        if bal is None: bal = 10000.0 if 'GBW' in str(p) else 100000.0
        out.append(dict(o=t['open_time'], c=t['close_time'], r=t['net_profit'] / (0.01 * bal), side=t['side'])); bal += t['net_profit']
    return out
def stats(x, end):
    R = [r['r'] for r in x]; w = [v for v in R if v > 0]; l = [v for v in R if v < 0]; eq = pk = dd = 0.0; b = pb = 1.0; ddp = 0.0; yr = defaultdict(float)
    for r in x: eq += r['r']; pk = max(pk, eq); dd = max(dd, pk - eq); b *= 1 + 0.01 * r['r']; pb = max(pb, b); ddp = max(ddp, 1 - b / pb); yr[r['c'][:4]] += r['r']
    mo = (datetime.fromisoformat(end) - datetime(2020, 1, 1)).days / 30.4375
    return dict(trades=len(R), per_month=round(len(R) / mo, 1), per_day=round(len(R) / mo / 21.74, 2), R=round(sum(R), 1), PF=round(sum(w) / -sum(l), 2), win=round(100 * len(w) / len(R), 1),
                RR=round((sum(w) / len(w)) / (-sum(l) / len(l)), 2), return_pct=round((b - 1) * 100, 1), dd_R=round(dd, 1), dd_pct=round(ddp * 100, 1),
                longs=round(sum(r['r'] for r in x if r['side'] == 'Long'), 1), shorts=round(sum(r['r'] for r in x if r['side'] == 'Short'), 1), years={y: round(v, 1) for y, v in sorted(yr.items())})
out = {}; fig, ax = plt.subplots(2, 1, figsize=(12, 7.5), sharex=True); COL = {'Gold Band Wave': '#c98a00', 'Gold Breakout QL (Together)': '#2a78d6'}
for name, p in SRC.items():
    x = [r for r in rows(p) if r['o'] >= '2020-01-01']; end = x[-1]['c'][:10]
    out[name] = dict(full=stats(x, end), end=end, common=stats([r for r in x if r['o'] < '2026-11-06'], '2026-11-06'))
    d = [datetime.fromisoformat(r['c']) for r in x]; cr = []; cp = []; e = 0.0; b = 1.0
    for r in x: e += r['r']; b *= 1 + 0.01 * r['r']; cr.append(e); cp.append((b - 1) * 100)
    s = out[name]['full']
    ax[0].plot(d, cr, color=COL[name], lw=1.8, label=f"{name}: {s['R']:+.1f}R, PF {s['PF']}, win {s['win']}%, RR {s['RR']}")
    ax[1].plot(d, cp, color=COL[name], lw=1.8, label=f"{name}: {s['return_pct']:+.0f}%, DD {s['dd_pct']}%")
    print(name, out[name])
ax[0].set_ylabel('Cumulative R'); ax[1].set_ylabel('% return (1% risk, compounding)')
for a in ax: a.grid(alpha=.25); a.legend(frameon=False, loc='upper left')
ax[0].set_title('XAUUSD, native MT5 (every tick), 1% risk per trade, from 2020-01-01', loc='left', fontsize=10.5)
fig.tight_layout(); fig.savefig(H / 'VS_GBQL.png', dpi=115); (H / 'VS_GBQL.json').write_text(json.dumps(out, indent=1))
