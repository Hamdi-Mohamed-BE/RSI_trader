"""2026-12-24 owner: "show me the same graphs month by month for 2026". Same engine as perf.py / cont.py (continuous $100k, fixed $500 per trade, no target / stop / withdrawals),
window 2026-01-01 -> 2026-12-15 (fresh account on 1 Jan), NO GUARD vs OLD guard (CUR) vs NEW active rules (NEW_US2). Writes PERF2026.json, PERF2026_EQUITY_DD.png, PERF2026_MONTHLY.png."""
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
exec((H / 'cont.py').read_text(encoding='utf-8').split("out = {}")[0].replace("H = Path(__file__).resolve().parent", "H = Path(r'%s')" % H))
SHOW = {'NO GUARD': 'No guard', 'CUR': 'Old guard', 'NEW_US2': 'New rules (active)'}; RES = {}
MN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
for v in SHOW:
    f = VARS[v]; G = dict(__name__='wk', __file__=str(W)); exec(code, G); G['SRCF'] = H.parent / 'Aggressive Top EAs 2026-12-24/INPUTS-CUR.json'; G['EQ'] = []; G['SHR'] = []; G['FIXC'] = 100000.0
    vv = (f if f else (False, True, True, True, True)); vv = tuple(vv) + (False,) * (6 - len(vv)); G['FIT'], G['SPACING'], G['BESTCAP'], G['LOSS3'], G['LIM7'], G['US2'] = vv
    G['A'] = datetime(2026, 1, 1, tzinfo=G['PR']).timestamp(); G['Z'] = datetime(2026, 12, 15, tzinfo=G['PR']).timestamp()
    G['SPEC'] = {k: (dict(minimum=x[0], step=x[1]) if isinstance(x, tuple) else x) for k, x in G['SPEC'].items()}
    r = G['run'](100000.0, f is not None); tr = r['trades']; PR = G['PR']
    t = np.array([x[0] for x in G['EQ']]); eq = np.array([x[1] for x in G['EQ']]); bal = np.array([x[2] for x in G['EQ']])
    M = defaultdict(lambda: dict(trades=0, wins=0, gw=0.0, gl=0.0, net=0.0, blocked=0))
    for x in tr:
        m = datetime.fromtimestamp(x['cl'] or x['op'], PR).month; d = M[m]; d['trades'] += 1; d['wins'] += x['net'] > 0; d['net'] += x['net']; d['gw' if x['net'] > 0 else 'gl'] += abs(x['net'])
    for b in r['blocked']:
        ts = b.get('op', b.get('t'))
        if ts: M[datetime.fromtimestamp(ts, PR).month]['blocked'] += 1
    mon = {}; tm = np.array([datetime.fromtimestamp(s, PR).month for s in t])
    for m in sorted(M):
        sel = tm == m; i0 = int(np.argmax(sel)); pe = eq[:i0].max() if i0 else 100000.0; pb = bal[:i0].max() if i0 else 100000.0; e, b_ = np.r_[pe, eq[sel]], np.r_[pb, bal[sel]]
        d = M[m]; days = 11 if m == 12 else 21
        mon[MN[m - 1]] = dict(trades=d['trades'], per_day=round(d['trades'] / days, 1), win_pct=round(d['wins'] / max(1, d['trades']) * 100, 1), R=round(d['net'] / 500, 1), net=round(d['net']),
                              PF=round(d['gw'] / d['gl'], 2) if d['gl'] else None, blocked=d['blocked'],
                              floating_dd_R=round(float((np.maximum.accumulate(e) - e).max()) / 500, 1), closed_dd_R=round(float((np.maximum.accumulate(b_) - b_).max()) / 500, 1))
    pk = np.maximum.accumulate(eq); pkb = np.maximum.accumulate(bal)
    RES[v] = dict(label=SHOW[v], months=mon, total=dict(trades=len(tr), R=round(sum(x['net'] for x in tr) / 500, 1), net=round(sum(x['net'] for x in tr)), blocked=len(r['blocked']),
                  win_pct=round(sum(x['net'] > 0 for x in tr) / len(tr) * 100, 1), PF=round(sum(x['net'] for x in tr if x['net'] > 0) / -sum(x['net'] for x in tr if x['net'] < 0), 2),
                  floating_dd_R=round(float((pk - eq).max()) / 500, 1), closed_dd_R=round(float((pkb - bal).max()) / 500, 1)),
                  _t=t[::3].tolist(), _cumR=((eq[::3] - 100000) / 500).tolist(), _ddR=(-(pk - eq)[::3] / 500).tolist())
    print(v, json.dumps(RES[v]['total']), flush=True)
(H / 'PERF2026.json').write_text(json.dumps({k: {a: b for a, b in v.items() if not a.startswith('_')} for k, v in RES.items()}, indent=1), encoding='utf-8')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as mdates
C = {'NO GUARD': '#9aa3ad', 'CUR': '#e0a43a', 'NEW_US2': '#2f6fd6'}
fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1]))
for v in RES:
    d = [datetime.fromtimestamp(s) for s in RES[v]['_t']]; lw = 2.2 if v == 'NEW_US2' else 1.4
    a1.plot(d, RES[v]['_cumR'], color=C[v], lw=lw, label=f"{RES[v]['label']}: {RES[v]['total']['R']:+.0f}R (+\\${RES[v]['total']['net']:,})")
    a2.plot(d, RES[v]['_ddR'], color=C[v], lw=lw, label=f"{RES[v]['label']}: max {RES[v]['total']['floating_dd_R']:.1f}R")
a1.set_title('Best 1-Step profile 2026, \\$100k, fixed \\$500 (0.5%) per trade, 1 Jan to 15 Dec (in-sample replay)', fontsize=12, loc='left')
a1.set_ylabel('Cumulative R (floating equity)'); a1.grid(alpha=.25); a1.legend(loc='upper left', frameon=False)
a2.set_ylabel('Drawdown from peak (R)'); a2.grid(alpha=.25); a2.legend(loc='lower left', frameon=False, fontsize=9)
a2.xaxis.set_major_locator(mdates.MonthLocator()); a2.xaxis.set_major_formatter(mdates.DateFormatter('%b'))
for a in (a1, a2): a.spines[['top', 'right']].set_visible(False)
fig.tight_layout(); fig.savefig(H / 'PERF2026_EQUITY_DD.png', dpi=130)
fig, ax = plt.subplots(figsize=(12, 5)); ms = list(RES['NEW_US2']['months']); w = .27
for i, v in enumerate(RES):
    vals = [RES[v]['months'].get(m, {}).get('R', 0) for m in ms]; bars = ax.bar(np.arange(len(ms)) + (i - 1) * w, vals, w, color=C[v], label=RES[v]['label'])
    if v == 'NEW_US2':
        for b_, val in zip(bars, vals): ax.text(b_.get_x() + w / 2, val + (0.6 if val >= 0 else -2.2), f'{val:+.0f}', ha='center', fontsize=9, color='#1d3f7a')
ax.set_xticks(np.arange(len(ms))); ax.set_xticklabels([m + (' (to 15th)' if m == 'Dec' else '') for m in ms]); ax.axhline(0, color='#555', lw=.8)
ax.set_ylabel('R per month'); ax.set_title('2026 monthly R: no guard vs old guard vs new rules (\\$100k, \\$500 per trade)', loc='left'); ax.legend(frameon=False); ax.grid(axis='y', alpha=.25)
ax.spines[['top', 'right']].set_visible(False); fig.tight_layout(); fig.savefig(H / 'PERF2026_MONTHLY.png', dpi=130); print('saved')
