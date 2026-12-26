"""Stats + % balance chart for run.py. -> RESULTS.json, BALANCE_PCT.png"""
import importlib.util, json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD); BD.H = H
OUT = {}; CURVES = {}
for k in ('DION_1PCT', 'DIOFF_1PCT'):
    P = sorted(BD.positions(k), key=lambda p: max(e[0] for e in p['exits']))
    t = np.array([max(e[0] for e in p['exits']) for p in P], float); net = np.array([p['gross'] + p['com'] + p['swap'] for p in P])
    risk = np.array([abs(p['fill'] - p['sl']) * p['vol'] for p in P]); R = net / np.where(risk > 0, risk, np.nan)
    bal = 100000 + np.cumsum(net); peak = np.maximum.accumulate(np.r_[100000, bal])[1:]; dd = float(((peak - bal) / peak).max() * 100)
    first = datetime.fromtimestamp(min(p['op'] for p in P), timezone.utc); last = datetime.fromtimestamp(t[-1], timezone.utc); months = (last - first).days / 30.44
    yrs = {}
    for y in range(first.year, last.year + 1):
        m = np.array([datetime.fromtimestamp(x, timezone.utc).year == y for x in t]); b0 = 100000 + net[:np.argmax(m)].sum() if m.any() else None
        if m.any(): yrs[y] = dict(trades=int(m.sum()), R=round(float(np.nansum(R[m])), 1), pct=round(float(net[m].sum() / b0 * 100), 1), win=round(float((net[m] > 0).mean() * 100), 1))
    gw, gl = net[net > 0].sum(), -net[net < 0].sum()
    OUT[k] = dict(first_trade=first.date().isoformat(), last_exit=last.date().isoformat(), trades=len(P), per_month=round(len(P) / months, 1), per_day=round(len(P) / months / 21.74, 2),
                  R=round(float(np.nansum(R)), 1), return_pct=round(float((bal[-1] / 100000 - 1) * 100), 1), end_balance=round(float(bal[-1])), PF=round(float(gw / gl), 2),
                  win=round(float((net > 0).mean() * 100), 1), closed_dd_pct=round(dd, 1), cagr=round(float((bal[-1] / 100000) ** (12 / months) - 1) * 100, 1), years=yrs)
    CURVES[k] = (t, (bal / 100000 - 1) * 100); print(k, json.dumps(OUT[k]))
(H / 'RESULTS.json').write_text(json.dumps(OUT, indent=1), encoding='utf-8')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
fig, ax = plt.subplots(figsize=(11, 5.5), dpi=130)
for k, c, lab in (('DION_1PCT', '#2a6fdb', 'DI ON'), ('DIOFF_1PCT', '#d9822b', 'DI OFF')):
    t, y = CURVES[k]; o = OUT[k]
    ax.plot([datetime.fromtimestamp(x, timezone.utc) for x in t], y, color=c, lw=1.8, label=f"{lab}: {o['return_pct']:+.0f}%  ({o['R']:+.0f}R, {o['trades']} trades, PF {o['PF']}, DD {o['closed_dd_pct']}%)")
ax.axhline(0, color='#999', lw=0.8); ax.set_ylabel('Return on $100k (%)'); ax.grid(alpha=0.25); ax.legend(loc='upper left', frameon=False)
ax.set_title('Nasdaq 5M (EMA120 trail +0.5R) at 1% risk, compounding — native MT5, USTEC M1 data from Jul 2019', fontsize=11)
ax.xaxis.set_major_locator(md.YearLocator()); ax.xaxis.set_major_formatter(md.DateFormatter('%Y')); fig.tight_layout(); fig.savefig(H / 'BALANCE_PCT.png'); print('chart')
