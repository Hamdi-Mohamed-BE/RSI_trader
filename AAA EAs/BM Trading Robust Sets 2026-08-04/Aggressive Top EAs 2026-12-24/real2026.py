"""2026-12-24 owner: SIZE from argv (default 100000; "show me last year values on 10k real account" -> 10000). "show me run from last year without guard too (ignore the lost account, think about it like a 100k account with real capital)".
$100k real account, NO guard, NO prop rules (keeps trading whatever the drawdown), 2026-01-01 -> 2026-12-15 (data end), current profile vs Aggressive Top EAs.
Sizing as the no-guard builds: 0.5% of the CURRENT balance per trade, rounded UP to the lot step (broker minimum if below); 5-minute marks for floating equity.
Engine = Best 1-Step Last Week 2026-12-20/week.py run(guard=False) with the FTMO stop removed. No withdrawals. Margin not modelled."""
import json, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as mdates
H = Path(__file__).resolve().parent; B = H.parent; W = B / 'Best 1-Step Last Week 2026-12-20/week.py'
src = W.read_text(encoding='utf-8')
for a, b in [("    cands = [c for c in json.loads((H / 'INPUTS-WEEK.json').read_text())['candidates'] if A <= c['op'] < Z]", "    cands = [c for c in json.loads(SRCF.read_text())['candidates'] if A <= c['op'] < Z]"),
             ('        if failed: break\n', ''),
             ("        e = eq(); mineq = min(mineq, (e, t));", "        EQ.append((t, eq(), bal)); e = eq(); mineq = min(mineq, (e, t));")]:
    assert src.count(a) == 1, a[:50]; src = src.replace(a, b)
SIZE = float(sys.argv[1]) if len(sys.argv) > 1 else 100000.0; TAGS = '' if SIZE == 100000 else f'_{int(SIZE)}'
code = compile(src.split("if __name__ == '__main__':")[0], 'real', 'exec'); out = {}; curves = {}
PRAGUE_A = None
for name, lab in (('CUR', 'Current profile (12 EAs)'), ('AGG', 'Aggressive Top EAs (12 EAs)')):
    G = dict(__name__='wk', __file__=str(W)); exec(code, G)
    G['A'] = datetime(2026, 1, 1, tzinfo=G['PR']).timestamp(); G['Z'] = datetime(2026, 12, 15, tzinfo=G['PR']).timestamp(); G['SRCF'] = H / f'INPUTS-{name}.json'; G['EQ'] = []; G['SPEC']['US500'] = dict(minimum=0.05, step=0.01)
    r = G['run'](SIZE, False); EQ = G['EQ']; tr = r['trades']
    t = np.array([x[0] for x in EQ]); eqv = np.array([x[1] for x in EQ]); balv = np.array([x[2] for x in EQ])
    fdd = float(((np.maximum.accumulate(eqv) - eqv) / np.maximum.accumulate(eqv)).max() * 100); cdd = float(((np.maximum.accumulate(balv) - balv) / np.maximum.accumulate(balv)).max() * 100)
    mon = defaultdict(lambda: dict(trades=0, R=0.0, net=0.0)); 
    for x in tr:
        m = datetime.fromtimestamp(x['cl'] or x['op'], timezone.utc).strftime('%Y-%m'); mon[m]['trades'] += 1; mon[m]['R'] += x['R']; mon[m]['net'] += x['net']
    bal = SIZE; rows = []
    for m in sorted(mon):
        start = bal; bal += mon[m]['net']; rows.append(dict(month=m, trades=mon[m]['trades'], R=round(mon[m]['R'], 1), net=round(mon[m]['net']), ret_pct=round(mon[m]['net'] / start * 100, 1), end_balance=round(bal)))
    mins = [x for x in tr if x['risk'] > SIZE * 0.0075]; print(name, 'trades risking > 0.75% at entry (minimum-lot rounding):', len(mins), 'of', len(tr), 'max risk', round(max(x['risk'] for x in tr), 2), flush=True)
    R = sum(x['R'] for x in tr); w = [x['net'] for x in tr if x['net'] > 0]; l = [x['net'] for x in tr if x['net'] < 0]
    mo = (datetime(2026, 12, 15) - datetime(2026, 1, 1)).days / 30.4375
    out[name] = dict(label=lab, trades=len(tr), per_month=round(len(tr) / mo, 1), per_day=round(len(tr) / mo / 21.74, 2), R=round(R, 1), end_balance=round(r['end_balance']),
                     return_pct=round((r['end_balance'] / SIZE - 1) * 100, 1), PF=round(sum(w) / -sum(l), 2), win=round(len(w) / len(tr) * 100, 1),
                     max_closed_dd_pct=round(cdd, 1), max_floating_dd_pct=round(fdd, 1), lowest_equity=r['lowest_equity'], ftmo_limit_would_have_hit=r['failed'], months=rows)
    curves[name] = (t, eqv, lab)
    print(json.dumps({k: v for k, v in out[name].items() if k != 'months'}), flush=True)
    for x in rows: print('  ', x)
(H / f'REAL2026{TAGS}.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
fig, ax = plt.subplots(figsize=(13, 6.5), dpi=120)
for (name, col) in (('CUR', '#0072B2'), ('AGG', '#D55E00')):
    t, e, lab = curves[name]; o = out[name]
    ax.plot([datetime.fromtimestamp(x, timezone.utc) for x in t], (e / SIZE - 1) * 100, color=col, lw=2,
            label=f"{lab}: {o['R']:+.0f}R, {o['return_pct']:+.1f}%, PF {o['PF']}, max DD closed {o['max_closed_dd_pct']}% / floating {o['max_floating_dd_pct']}%, {o['per_month']:.0f} trades/month")
ax.axhline(0, color='#999', lw=0.8); ax.grid(alpha=0.25); ax.set_ylabel(f'Account return % (floating equity), \\${SIZE:,.0f} start')
ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter('%b'))
ax.set_title(f'2026 on a \\${SIZE:,.0f} real account, NO guard, no prop rules: 0.5% of the current balance per trade, compounding, no withdrawals (2026-01-01 -> 2026-12-15)', fontsize=10, loc='left')
ax.legend(loc='upper left', frameon=False, fontsize=9); fig.tight_layout(); fig.savefig(H / f'REAL2026{TAGS}.png'); print('saved')
