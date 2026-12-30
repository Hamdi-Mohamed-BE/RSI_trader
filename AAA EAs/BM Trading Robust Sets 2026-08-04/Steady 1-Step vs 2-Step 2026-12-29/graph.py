"""RESULTS.json -> STEPS_COMPARE.png, RUN_2026.png, DETAIL_2026.json"""
import json
from collections import defaultdict
from datetime import date
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
from matplotlib.ticker import FuncFormatter
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; R = json.loads((H / 'RESULTS.json').read_text()); C1, C2 = '#1f5fa8', '#d9822b'
fig, axs = plt.subplots(1, 3, figsize=(19, 6.2), gridspec_kw=dict(width_ratios=[1.3, 1.2, 0.9]))
ax = axs[0]
for nm, col in (('1-Step', C1), ('2-Step', C2)):
    ps = R[f'{nm} per_start']; d = np.array([r.get('pass_days', 10 ** 6) for r in ps]); x = np.arange(1, 181); h = R[f'{nm} history']
    ax.plot(x, [100 * (d <= k).mean() for k in x], color=col, lw=2.4, label=f"{nm}: 30 d {h['pass_30']}%, 60 d {h['pass_60']}%, 180 d {h['pass_180']}%, lost {h['lost']}%")
for k in (30, 60, 90): ax.axvline(k, color='#999', lw=.8, ls=':')
ax.set_title('Challenge passed by day (1,030 weekday starts 2022-25)', fontsize=10.5); ax.set_xlabel('days since start'); ax.set_ylabel('% passed'); ax.set_ylim(0, 100)
ax.grid(alpha=.25); ax.legend(fontsize=8.5, loc='lower right', frameon=False)
ax = axs[1]; h1, h2 = R['1-Step history'], R['2-Step history']
labs = ['pass <=30 d', 'pass <=60 d', 'pass <=90 d', 'pass <=180 d', 'challenge lost', 'funded lost 12 m']
v1 = [h1['pass_30'], h1['pass_60'], h1['pass_90'], h1['pass_180'], h1['lost'], h1['funded_lost_12m_pct']]
v2 = [h2['pass_30'], h2['pass_60'], h2['pass_90'], h2['pass_180'], h2['lost'], h2['funded_lost_12m']]; x = np.arange(len(labs)); w = .38
for off, v, col, nm in ((-w / 2, v1, C1, '1-Step'), (w / 2, v2, C2, '2-Step')):
    ax.bar(x + off, v, w - .03, color=col, label=nm)
    for xx, vv in zip(x + off, v): ax.text(xx, vv + 1, f'{vv:g}', ha='center', fontsize=8)
ax.set_xticks(x, labs, fontsize=8.5); ax.set_ylim(0, 110); ax.set_ylabel('%'); ax.grid(axis='y', alpha=.25); ax.legend(fontsize=9, frameon=False)
ax.set_title(f"Median days to pass: 1-Step {h1['days_median']:g}, 2-Step {h2['days_median']:g}", fontsize=10.5)
ax = axs[2]
t1 = [sum(p for _, p in r['pays']) / 1000 for r in R['1-Step per_start'] if r.get('full3y')]; t2 = [sum(p for _, p in r['pays']) / 1000 for r in R['2-Step per_start'] if r.get('full3y')]
bp = ax.boxplot([t1, t2], tick_labels=['1-Step\n(0.5%, 90% split)', '2-Step\n(0.4%, 80% split)'], patch_artist=True, showfliers=False, widths=.55)
for b, col in zip(bp['boxes'], (C1, C2)): b.set_facecolor(col); b.set_alpha(.75)
for i, t in enumerate((t1, t2)): ax.text(i + 1.3, np.median(t), f'${np.median(t):,.0f}k', va='center', fontsize=9)
ax.set_ylabel('USD thousands'); ax.grid(axis='y', alpha=.25); ax.set_title('Funded: payouts over 3 years per $100k account', fontsize=10.5)
fig.suptitle('Steady (current one-click build) on FTMO 1-Step vs FTMO 2-Step - $100k, FTMO prices 2022-2026, guards as in the Steady BATs', fontsize=12.5)
fig.tight_layout(); fig.savefig(H / 'STEPS_COMPARE.png', dpi=100)
# 2026 detail
fig, axs = plt.subplots(3, 1, figsize=(17, 13), gridspec_kw=dict(height_ratios=[1.2, 1, 1])); det = {}
ax = axs[0]
for nm, col in (('1-Step', C1), ('2-Step', C2)):
    P = R[f'2026 {nm}']; ds = sorted(P['daily']); xs = [date.fromisoformat(d) for d in ds]; cum = np.cumsum([P['daily'][d] for d in ds]) / 1000
    ax.plot(xs, cum, color=col, lw=2, label=f"{nm}: closed P&L of the account(s); {len(P['payouts'])} payouts ${P['paid']:,.0f}, fees ${P['fees']:,.0f}, net ${P['net']:,.0f}")
    pc = 0.0
    for d, p in P['payouts']:
        pc += p; ax.scatter([date.fromisoformat(d)], [pc / 1000], color=col, marker='v', s=40, zorder=5)
    pc = np.cumsum([p for _, p in P['payouts']]) / 1000
    ax.step([date(2026, 1, 1)] + [date.fromisoformat(d) for d, _ in P['payouts']] + [date(2026, 12, 15)], np.r_[0, pc, pc[-1] if len(pc) else 0], where='post', color=col, lw=1.2, ls='--')
    for e in P['events']:
        if 'passed' in e: ax.axvline(date.fromisoformat(e.split(' ')[-1]), color=col, lw=1, ls=':')
    v = np.array([P['daily'][d] for d in ds]); mon = defaultdict(float)
    for d in ds: mon[d[:7]] += P['daily'][d]
    o = np.argsort(v); det[nm] = dict(events=P['events'], payouts=P['payouts'], paid=P['paid'], fees=P['fees'], net=P['net'], trading_days=len(ds), green=int((v > 0).sum()), red=int((v < 0).sum()),
                                      best_days=[(ds[i], round(v[i])) for i in o[::-1][:5]], worst_days=[(ds[i], round(v[i])) for i in o[:5]], months={k: round(x) for k, x in sorted(mon.items())})
ax.set_title('2026 path, $100k: solid = cumulative closed P&L of the account(s), dashed = cumulative payouts received (triangles), dotted = challenge passed', fontsize=10.5)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'${v:,.0f}k')); ax.grid(alpha=.25); ax.legend(fontsize=9, frameon=False, loc='upper left')
for ax, nm, col in ((axs[1], '1-Step', C1), (axs[2], '2-Step', C2)):
    P = R[f'2026 {nm}']; ds = sorted(P['daily']); v = np.array([P['daily'][d] for d in ds]); xs = [date.fromisoformat(d) for d in ds]
    ax.bar(xs, v, color=['#2ca02c' if q > 0 else '#d62728' for q in v], width=1.0); dt = det[nm]
    for d, q in dt['best_days'][:3] + dt['worst_days'][:3]: ax.annotate(f'{d[5:]}\n${q:+,.0f}', (date.fromisoformat(d), q), ha='center', va='bottom' if q > 0 else 'top', fontsize=8)
    for d, p in P['payouts']: ax.axvline(date.fromisoformat(d), color=col, alpha=.3)
    ax.set_title(f"{nm}: closed P&L per day (USD) - {dt['green']} green / {dt['red']} red days, best ${dt['best_days'][0][1]:+,} worst ${dt['worst_days'][0][1]:+,}; coloured lines = payouts", fontsize=10.5)
    ax.grid(alpha=.25); ax.set_ylabel('USD per day')
fig.tight_layout(); fig.savefig(H / 'RUN_2026.png', dpi=100); (H / 'DETAIL_2026.json').write_text(json.dumps(det, indent=1)); print(json.dumps(det, indent=1)[:4000])
