"""2026-12-24 owner: "show me graphs / details of the new profile performance, yearly breakdown and DD graph". Continuous $100k account 2020-01-01 -> 2026-12-15, fixed $500 risk per
trade (FIXC 100k = 0.5%, no compounding, no target / breach stop / withdrawals) = cont.py engine; NO GUARD vs OLD guard (CUR) vs NEW active rules (NEW_US2). Writes PERF.json,
PERF_EQUITY_DD.png, PERF_YEARLY.png. In-sample replay of the native profile ledgers (INPUTS-CUR: 12 EAs, Nasdaq 5M EMA120 DI ON, Gold Donchian)."""
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
exec((H / 'cont.py').read_text(encoding='utf-8').split("out = {}")[0].replace("H = Path(__file__).resolve().parent", "H = Path(r'%s')" % H))
SHOW = {'NO GUARD': 'No guard', 'CUR': 'Old guard', 'NEW_US2': 'New rules (active)'}; RES = {}
for v in SHOW:
    f = VARS[v]; G = dict(__name__='wk', __file__=str(W)); exec(code, G); G['SRCF'] = H.parent / 'Aggressive Top EAs 2026-12-24/INPUTS-CUR.json'; G['EQ'] = []; G['SHR'] = []; G['FIXC'] = 100000.0
    vv = (f if f else (False, True, True, True, True)); vv = tuple(vv) + (False,) * (6 - len(vv)); G['FIT'], G['SPACING'], G['BESTCAP'], G['LOSS3'], G['LIM7'], G['US2'] = vv
    G['A'] = datetime(2020, 1, 1, tzinfo=G['PR']).timestamp(); G['Z'] = datetime(2026, 12, 15, tzinfo=G['PR']).timestamp()
    G['SPEC'] = {k: (dict(minimum=x[0], step=x[1]) if isinstance(x, tuple) else x) for k, x in G['SPEC'].items()}
    r = G['run'](100000.0, f is not None); tr = r['trades']; PR = G['PR']
    t = np.array([x[0] for x in G['EQ']]); eq = np.array([x[1] for x in G['EQ']]); bal = np.array([x[2] for x in G['EQ']])
    Y = defaultdict(lambda: dict(trades=0, wins=0, gw=0.0, gl=0.0, net=0.0, blocked=0)); EA = defaultdict(lambda: dict(trades=0, net=0.0))
    for x in tr:
        y = datetime.fromtimestamp(x['cl'] or x['op'], PR).year; d = Y[y]; d['trades'] += 1; d['wins'] += x['net'] > 0; d['net'] += x['net']
        d['gw' if x['net'] > 0 else 'gl'] += abs(x['net']); EA[x['ea']]['trades'] += 1; EA[x['ea']]['net'] += x['net']
    for b in r['blocked']: Y[datetime.fromtimestamp(b.get('op', b.get('t', 0)), PR).year]['blocked'] += 1
    yrs = {}
    for y in sorted(Y):
        m = np.array([datetime.fromtimestamp(s, PR).year == y for s in t]); e, b_ = eq[m], bal[m]
        start_pk_e = eq[:np.argmax(m)].max() if np.argmax(m) > 0 else 100000.0; start_pk_b = bal[:np.argmax(m)].max() if np.argmax(m) > 0 else 100000.0
        d = Y[y]; months = 12 if y < 2026 else 11.5
        yrs[y] = dict(trades=d['trades'], per_month=round(d['trades'] / months, 1), per_day=round(d['trades'] / (months * 21), 2), win_pct=round(d['wins'] / max(1, d['trades']) * 100, 1),
                      R=round(d['net'] / 500, 1), net=round(d['net']), PF=round(d['gw'] / d['gl'], 2) if d['gl'] else None, blocked=d['blocked'],
                      closed_dd_R=round(float((np.maximum.accumulate(np.r_[start_pk_b, b_]) - np.r_[start_pk_b, b_]).max()) / 500, 1),
                      floating_dd_R=round(float((np.maximum.accumulate(np.r_[start_pk_e, e]) - np.r_[start_pk_e, e]).max()) / 500, 1))
    pk = np.maximum.accumulate(eq); pkb = np.maximum.accumulate(bal)
    RES[v] = dict(label=SHOW[v], years=yrs, total=dict(trades=len(tr), R=round(sum(x['net'] for x in tr) / 500, 1), net=round(sum(x['net'] for x in tr)), blocked=len(r['blocked']),
                  win_pct=round(sum(x['net'] > 0 for x in tr) / len(tr) * 100, 1), PF=round(sum(x['net'] for x in tr if x['net'] > 0) / -sum(x['net'] for x in tr if x['net'] < 0), 2),
                  closed_dd_R=round(float((pkb - bal).max()) / 500, 1), floating_dd_R=round(float((pk - eq).max()) / 500, 1)),
                  ea={k: dict(trades=v_['trades'], R=round(v_['net'] / 500, 1)) for k, v_ in sorted(EA.items(), key=lambda z: -z[1]['net'])},
                  _t=t[::20].tolist(), _cumR=((eq[::20] - 100000) / 500).tolist(), _ddR=(-(pk - eq)[::20] / 500).tolist())
    print(v, json.dumps(RES[v]['total']), flush=True)
(H / 'PERF.json').write_text(json.dumps({k: {a: b for a, b in v.items() if not a.startswith('_')} for k, v in RES.items()}, indent=1), encoding='utf-8')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as mdates
C = {'NO GUARD': '#9aa3ad', 'CUR': '#e0a43a', 'NEW_US2': '#2f6fd6'}
fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1]))
for v in RES:
    d = [datetime.fromtimestamp(s) for s in RES[v]['_t']]; lw = 2.2 if v == 'NEW_US2' else 1.4
    a1.plot(d, RES[v]['_cumR'], color=C[v], lw=lw, label=f"{RES[v]['label']}: {RES[v]['total']['R']:+.0f}R (+\\${RES[v]['total']['net']:,})")
    a2.plot(d, RES[v]['_ddR'], color=C[v], lw=lw, label=f"{RES[v]['label']}: max {RES[v]['total']['floating_dd_R']:.1f}R")
a1.set_title('Best 1-Step profile, $100k, fixed $500 (0.5%) per trade, 2020-01 to 2026-12-15 (in-sample replay)'.replace('$', '\\$'), fontsize=12, loc='left')
a1.set_ylabel('Cumulative R (floating equity)'); a1.grid(alpha=.25); a1.legend(loc='upper left', frameon=False)
a2.set_ylabel('Drawdown from peak (R)'); a2.grid(alpha=.25); a2.legend(loc='lower left', frameon=False, fontsize=9); a2.xaxis.set_major_locator(mdates.YearLocator())
for a in (a1, a2): a.spines[['top', 'right']].set_visible(False)
fig.tight_layout(); fig.savefig(H / 'PERF_EQUITY_DD.png', dpi=130)
fig, ax = plt.subplots(figsize=(12, 5)); ys = sorted(RES['NEW_US2']['years']); w = .27
for i, v in enumerate(RES):
    vals = [RES[v]['years'][y]['R'] for y in ys]; bars = ax.bar(np.arange(len(ys)) + (i - 1) * w, vals, w, color=C[v], label=RES[v]['label'])
    if v == 'NEW_US2':
        for b_, val in zip(bars, vals): ax.text(b_.get_x() + w / 2, val + (2 if val >= 0 else -6), f'{val:+.0f}', ha='center', fontsize=9, color='#1d3f7a')
ax.set_xticks(np.arange(len(ys))); ax.set_xticklabels([f'{y}' + (' (to 15 Dec)' if y == 2026 else '') for y in ys]); ax.axhline(0, color='#555', lw=.8)
ax.set_ylabel('R per year'); ax.set_title('Yearly R: no guard vs old guard vs new rules ($100k, $500 per trade)'.replace('$', '\\$'), loc='left'); ax.legend(frameon=False); ax.grid(axis='y', alpha=.25)
ax.spines[['top', 'right']].set_visible(False); fig.tight_layout(); fig.savefig(H / 'PERF_YEARLY.png', dpi=130); print('saved')
