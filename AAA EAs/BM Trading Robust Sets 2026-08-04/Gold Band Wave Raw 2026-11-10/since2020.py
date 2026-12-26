"""Owner 2026-12-26: Gold Band Wave raw (native MT5 Model 4, XAUUSD, 1% of balance, run 2026-11-10, trades to 2026-11-06) from 2020-01-01: PF, win, RR, % return, graph.
R = net / (1% of the balance before the trade), as in gbw.py rows_of. % return = compounding $10k from 2020-01-01 at 1% (re-scaled R path). -> SINCE2020.json, SINCE2020.png"""
import gzip, json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent
T = sorted(json.loads(gzip.open(H / 'native/nw-XAUUSD-GBW-all/trades.json.gz').read()), key=lambda t: t['close_time']); bal = 10000.0; rows = []
for t in T:
    rows.append(dict(o=t['open_time'], c=t['close_time'], r=t['net_profit'] / (0.01 * bal), side=t['side'])); bal += t['net_profit']
x = [r for r in rows if r['o'] >= '2020-01-01']; R = [r['r'] for r in x]
w = [v for v in R if v > 0]; l = [v for v in R if v < 0]; eq = pk = dd = 0.0; b = pb = 10000.0; ddp = 0.0; yr = defaultdict(float); cum = []; pct = []
for r in x:
    eq += r['r']; pk = max(pk, eq); dd = max(dd, pk - eq); b *= 1 + 0.01 * r['r']; pb = max(pb, b); ddp = max(ddp, 1 - b / pb); yr[r['c'][:4]] += r['r']; cum.append(eq); pct.append((b / 1e4 - 1) * 100)
mo = (datetime.fromisoformat('2026-11-06') - datetime(2020, 1, 1)).days / 30.4375
side = {s: round(sum(r['r'] for r in x if r['side'] == s), 1) for s in ('Long', 'Short')}
out = dict(trades=len(R), per_month=round(len(R) / mo, 1), per_day=round(len(R) / mo / 21.74, 2), R=round(sum(R), 1), PF=round(sum(w) / -sum(l), 2), win=round(100 * len(w) / len(R), 1),
           avg_win=round(sum(w) / len(w), 2), avg_loss=round(sum(l) / len(l), 2), RR=round((sum(w) / len(w)) / (-sum(l) / len(l)), 2), closed_dd_R=round(dd, 1),
           return_pct_compound=round(pct[-1], 1), return_pct_simple=round(sum(R), 1), closed_dd_pct=round(ddp * 100, 1), years={y: round(v, 1) for y, v in sorted(yr.items())}, by_side=side,
           best_trade=round(max(R), 2), worst_trade=round(min(R), 2))
print(out); (H / 'SINCE2020.json').write_text(json.dumps(out, indent=1))
fig, ax = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
d = [datetime.fromisoformat(r['c']) for r in x]
ax[0].plot(d, cum, color='#c98a00', lw=1.8); ax[0].set_ylabel('Cumulative R'); ax[0].grid(alpha=.25)
ax[0].set_title(f"Gold Band Wave (XAUUSD H1), native MT5, 2020-01-01 -> 2026-11-06: {out['trades']} trades, {out['R']:+.1f}R, PF {out['PF']}, win {out['win']}%, RR {out['RR']}", loc='left', fontsize=10.5)
ax[1].plot(d, pct, color='#2a78d6', lw=1.8); ax[1].set_ylabel('% return ($10k, 1% risk, compounding)'); ax[1].grid(alpha=.25)
fig.tight_layout(); fig.savefig(H / 'SINCE2020.png', dpi=115)
