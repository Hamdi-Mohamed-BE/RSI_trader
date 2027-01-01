"""Graph of the version to apply (live long-only EA, native MT5 on FTMO BTC, FTMO commission): cumulative R + drawdown + R per year -> LIVE_LONG.png"""
import sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
src = (H / 'analyze.py').read_text(encoding='utf-8').split('\nout = {}')[0]; A = type(sys)('an'); A.__file__ = str(H / 'analyze.py'); exec(compile(src, 'analyze.py', 'exec'), A.__dict__)
r = sorted(A.rows('BTCUSD.ftm2-pdhl-LIVE')); UTC = timezone.utc
t = [datetime.fromtimestamp(q[1], UTC) for q in r]; v = np.array([q[2] for q in r]); e = np.cumsum(v); dd = e - np.maximum.accumulate(np.r_[0, e])[1:]
s = A.stats(r, '2020-01-01', A.END); usd = 62.5
import matplotlib; matplotlib.use('Agg'); matplotlib.rcParams['text.usetex'] = False; matplotlib.rcParams['text.parse_math'] = False; import matplotlib.pyplot as plt, matplotlib.dates as md
fig, (ax, bx, cx) = plt.subplots(3, 1, figsize=(13, 10), dpi=140, gridspec_kw=dict(height_ratios=[3, 1.2, 1.3]))
ax.plot(t, e, color='#2a6fdb', lw=1.8); ax.axhline(0, color='#888', lw=0.6)
ax.set_title(f"BTC prior-day high breakout, LONG ONLY - live EA (buy stop at yesterday's high, midpoint stop, out 23:00 UTC), native MT5 on FTMO BTC prices + FTMO commission\n"
             f"2020 -> 2026-12-26: {s['R']:+.1f}R, PF {s['PF']}, win {s['win']}%, {s['trades']} trades ({s['per_month']}/month), max DD {s['dd']}R  |  $25k at 0.25% (1R = $62.50): "
             f"+${s['R'] * usd:,.0f}, max DD ${s['dd'] * usd:,.0f}", fontsize=10)
ax.set_ylabel('Cumulative R'); ax2 = ax.twinx(); ax2.set_ylim(np.array(ax.get_ylim()) * usd); ax2.set_ylabel('USD on $25k at 0.25%')
bx.fill_between(t, dd, 0, color='#c0392b', alpha=0.35, lw=0); bx.plot(t, dd, color='#c0392b', lw=0.8); bx.set_ylabel('Drawdown (R)')
k = int(np.argmin(dd)); bx.annotate(f"max DD {dd[k]:.1f}R (${-dd[k] * usd:,.0f}) on {t[k]:%Y-%m-%d}", (t[k], dd[k]), xytext=(10, -2), textcoords='offset points', fontsize=8.5, va='top')
bx2 = bx.twinx(); bx2.set_ylim(np.array(bx.get_ylim()) * usd); bx2.set_ylabel('USD')
yrs = range(2020, 2027); yv = [sum(q[2] for q in r if datetime.fromtimestamp(q[0], UTC).year == y) for y in yrs]; yn = [sum(1 for q in r if datetime.fromtimestamp(q[0], UTC).year == y) for y in yrs]
cx.bar(range(len(yv)), yv, color=['#2a6fdb' if x >= 0 else '#c0392b' for x in yv])
for i, (x, n) in enumerate(zip(yv, yn)): cx.text(i, x + (1.5 if x >= 0 else -1.5), f"{x:+.1f}R\n${x * usd:+,.0f} | {n} tr", ha='center', va='bottom' if x >= 0 else 'top', fontsize=7.5)
cx.set_xticks(range(len(yv))); cx.set_xticklabels([str(y) for y in yrs][:-1] + ['2026 (to Dec 26)']); cx.axhline(0, color='#888', lw=0.6); cx.set_ylabel('R per year'); cx.set_ylim(min(yv) - 10, max(yv) + 22)
for a in (ax, bx): a.xaxis.set_major_locator(md.YearLocator()); a.xaxis.set_major_formatter(md.DateFormatter('%Y'))
for a in (ax, bx, cx, ax2, bx2):
    for sp in ('top',): a.spines[sp].set_visible(False)
fig.tight_layout(); fig.savefig(H / 'LIVE_LONG.png'); print(s, [round(x, 1) for x in yv], yn)
