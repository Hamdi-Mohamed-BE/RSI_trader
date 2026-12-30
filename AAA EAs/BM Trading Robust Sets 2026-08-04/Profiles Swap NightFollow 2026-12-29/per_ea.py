"""Owner 2026-12-29: 'show me all EAs graphs' - every EA of the current Steady profile (INPUTS-STD_OLD_NAS = one-click FTMO BATs, 14 charts), FTMO prices, weekend / holiday
flat applied, 2022-01-03 -> 2026-12-15, each EA alone, 1R = its stop (0.5% risk). The 26 Dec 100% version = the same minus Nasdaq 5M. -> PER_EA.png, PER_EA_YEARS.png, PER_EA.json"""
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
H = Path(__file__).resolve().parent; matplotlib.rcParams['text.parse_math'] = False
NAME = {'range-breakout-gold': 'Gold Range Breakout', 'nasdaq-5m-candle-momentum': 'Nasdaq 5M (DI ON, EMA120 trail)', 'gold-breakout-ql-a': 'Gold Channel Breakout',
        'btc-gold-breakout-ql': 'BTC Channel Breakout (weekdays)', 'viewer-ndq-nx': 'Nasdaq Efficiency Breakout', 'overnight-bias-orb': 'Nasdaq Overnight Bias ORB',
        'usdjpy-london-open-momentum': 'USDJPY London', 'usdjpy-gotobi': 'USDJPY Gotobi', 'nq-box-b2': 'NQ Premarket Box B2', 'xau-rsi-vwap': 'Gold RSI VWAP',
        'twin-mom': 'Nasdaq Morning Momentum', 'donchian-scalper-xau': 'Gold Donchian Scalper', 'orb-volume-profile-volume-confirmed': 'Gold ORB Volume Profile VC',
        'us100-selective-orb-v3': 'US100 Selective ORB V3'}
c = json.loads((H / 'INPUTS-STD_OLD_NAS.json').read_text())['candidates']; T0 = datetime(2022, 1, 3, tzinfo=timezone.utc).timestamp(); T1 = datetime(2026, 12, 15, tzinfo=timezone.utc).timestamp()
months = (T1 - T0) / (86400 * 30.4375); R = lambda z: (z['unit_gross'] + z['unit_commission'] + z['unit_swap']) / z['unit_risk']; dt = lambda t: datetime.fromtimestamp(t, timezone.utc)
by = defaultdict(list)
for z in c: by[z['ea']].append(z)
def stats(zs):
    zs = sorted(zs, key=lambda z: z['cl']); r = np.array([R(z) for z in zs]); cr = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.concatenate([[0], cr]))[1:] - cr)); neg = -r[r < 0].sum()
    yrs = defaultdict(float); mon = defaultdict(float)
    for z, x in zip(zs, r): yrs[dt(z['cl']).year] += x; mon[dt(z['cl']).strftime('%Y-%m')] += x
    return zs, r, cr, dict(trades=len(r), per_month=round(len(r) / months, 1), per_day=round(len(r) / (months * 21.74), 2), R=round(float(cr[-1]), 1), win=round(float(np.mean(r > 0)) * 100, 1),
                           PF=round(float(r[r > 0].sum() / neg), 2), avg_R=round(float(r.mean()), 3), maxDD_R=round(dd, 1), R_per_DD=round(float(cr[-1]) / dd, 1) if dd else None,
                           green_months=f"{sum(v > 0 for v in mon.values())}/{len(mon)}", years={y: round(v, 1) for y, v in sorted(yrs.items())})
S = {k: stats(v) for k, v in by.items()}; order = sorted(S, key=lambda k: -S[k][3]['R'])
fig, axs = plt.subplots(4, 4, figsize=(22, 16)); axs = axs.ravel()
def panel(a, zs, r, cr, s, title, col):
    t = [dt(z['cl']) for z in zs]; a.plot(t, cr, color=col, lw=1.4); a.fill_between(t, cr - np.maximum.accumulate(cr), 0, color='#d62728', alpha=.25)
    a.axhline(0, color='#888', lw=.7); a.grid(alpha=.25); a.tick_params(labelsize=7)
    a.set_title(f"{title}\n{s['R']:+.1f}R | PF {s['PF']:.2f} | win {s['win']:.0f}% | max DD {s['maxDD_R']:.1f}R\n{s['trades']} trades, {s['per_month']}/month, {s['per_day']}/day | green months {s['green_months']}", fontsize=8.5)
for i, k in enumerate(order): panel(axs[i], *S[k], NAME.get(k, k), '#d97706' if k == 'nasdaq-5m-candle-momentum' else '#2a6fdb')
zs, r, cr, s = stats(c); panel(axs[14], zs, r, cr, s, 'WHOLE PROFILE (current, 14 charts)', '#111')
w = [z for z in c if z['ea'] != 'nasdaq-5m-candle-momentum']; zs2, r2, cr2, s2 = stats(w); panel(axs[15], zs2, r2, cr2, s2, '26 Dec version (same, without Nasdaq 5M)', '#555')
fig.suptitle('Current Steady profile - every EA alone, FTMO prices, weekend / holiday flat, 3 Jan 2022 -> 15 Dec 2026 (cumulative R, red = drawdown from the high). Nasdaq 5M in orange = only EA not in the 26 Dec version.', fontsize=12)
fig.tight_layout(); fig.savefig(H / 'PER_EA.png', dpi=95)
yrs = [2022, 2023, 2024, 2025, 2026]; rows = order + ['__all', '__dec']; M = np.array([[ (S[k][3] if k in S else (s if k == '__all' else s2))['years'].get(y, 0.0) for y in yrs] for k in rows])
fig2, a = plt.subplots(figsize=(11, 9)); lim = np.max(np.abs(M[:-2])); im = a.imshow(M[:-2] if False else M, cmap='RdYlGn', vmin=-lim, vmax=lim, aspect='auto')
lbl = [NAME.get(k, k) for k in order] + ['WHOLE PROFILE (current)', '26 Dec version']
a.set_yticks(range(len(rows))); a.set_yticklabels(lbl, fontsize=9); a.set_xticks(range(len(yrs))); a.set_xticklabels([str(y) + (' (to 15 Dec)' if y == 2026 else '') for y in yrs])
for i in range(len(rows)):
    for j in range(len(yrs)): a.text(j, i, f'{M[i, j]:+.1f}', ha='center', va='center', fontsize=8.5, color='white' if i >= len(order) else 'black', fontweight='bold' if i >= len(order) else 'normal')
a.axhline(len(order) - .5, color='black', lw=2); a.set_title('R per year, each EA alone (FTMO prices, weekend flat). Colours capped at the largest single-EA year.', fontsize=10)
fig2.tight_layout(); fig2.savefig(H / 'PER_EA_YEARS.png', dpi=100)
(H / 'PER_EA.json').write_text(json.dumps({NAME.get(k, k): S[k][3] for k in order} | {'WHOLE PROFILE (current)': s, '26 Dec version': s2}, indent=1))
for k in order: print(f"{NAME.get(k,k):34s} {S[k][3]['trades']:5d} {S[k][3]['per_month']:6.1f} {S[k][3]['R']:+7.1f} PF {S[k][3]['PF']:.2f} win {S[k][3]['win']:.0f} DD {S[k][3]['maxDD_R']:.1f} {S[k][3]['years']}")
print('ALL', s); print('DEC', s2)
