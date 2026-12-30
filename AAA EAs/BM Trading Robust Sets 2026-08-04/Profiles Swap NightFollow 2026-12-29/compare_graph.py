"""Graphs for compare.py (COMPARE.json + INPUTS-STD_OLD / STD_OLD_NAS streams) -> COMPARE.png"""
import json
from datetime import date, datetime, timezone
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
from matplotlib.ticker import FuncFormatter
H = Path(__file__).resolve().parent; matplotlib.rcParams['text.parse_math'] = False
D = json.loads((H / 'COMPARE.json').read_text()); names = list(D); COL = ['#2a6fdb', '#e07b00']; SH = ['Steady 100% version (26 Dec)', 'Current one-click (+ Nasdaq 5M, no 7/3)']
fig, ax = plt.subplots(2, 3, figsize=(20, 11)); a1, a2, a3, a4, a5, a6 = ax.ravel(); usd = FuncFormatter(lambda v, p: f'${v/1000:,.0f}k')
summary = {}
for i, v in enumerate(names):
    x = D[v]; ps = x['per_start']; h = x['history']['all starts']; pdays = np.array([p['pass_days'] for p in ps if p['ch'] == 'passed'])
    days = np.arange(0, 261); a1.plot(days, [100 * np.mean(pdays <= d) for d in days], color=COL[i], lw=2, label=f"{SH[i]}: {h['pass_180']:.0f}% by day 180, 100% by day {pdays.max()}")
    st = [datetime.fromisoformat(p['start']) for p in ps]; a2.scatter(st, [p['pass_days'] for p in ps], s=5, color=COL[i], alpha=.5, label=SH[i])
    full = [p for p in ps if p.get('full3y')]; months = np.arange(0, 37); cum = np.array([[sum(pay for d_, pay in p['pays'] if d_ <= m * 30.44) for m in months] for p in full])
    med = np.median(cum, 0); a3.plot(months, med, color=COL[i], lw=2, label=f"{SH[i]}: median ${med[-1]/1000:,.0f}k in 36 months ({len(full)} starts)")
    a3.fill_between(months, np.percentile(cum, 10, 0), np.percentile(cum, 90, 0), color=COL[i], alpha=.15)
    c = json.loads((H / f"INPUTS-{x['stream']}.json").read_text())['candidates']
    c = sorted([z for z in c if z['op'] >= datetime(2022, 1, 1, tzinfo=timezone.utc).timestamp()], key=lambda z: z['cl'])
    r = np.array([(z['unit_gross'] + z['unit_commission'] + z['unit_swap']) / z['unit_risk'] for z in c]); cr = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(cr) - cr))
    neg = -r[r < 0].sum(); months_n = (c[-1]['cl'] - c[0]['op']) / (86400 * 30.4375)
    a4.plot([datetime.fromtimestamp(z['cl'], timezone.utc) for z in c], cr, color=COL[i], lw=1.6, label=f"{SH[i].split(' (')[0]}: {cr[-1]:+.0f}R, PF {r[r>0].sum()/neg:.2f}, max DD {dd:.1f}R, {len(r)/months_n:.0f} trades/month")
    summary[v] = dict(pass_30=h['pass_30'], pass_60=h['pass_60'], pass_90=h['pass_90'], pass_180=h['pass_180'], pass_max_days=int(pdays.max()), days_median=h['days_median'], challenge_lost=h['lost'],
                      funded_lost_12m=h['funded_lost_12m_pct'], total_3y_median=h['total_3y_median'], per_month_alive_median=h['per_month_alive_median'], trades=len(r), R=round(float(cr[-1]), 1), maxDD_R=round(dd, 1),
                      paths={k: p['net'] for k, p in x['paths'].items()})
keys = ['pass_30', 'pass_60', 'pass_90', 'pass_180', 'challenge_lost', 'funded_lost_12m']; lab = ['pass\n<=30 d', 'pass\n<=60 d', 'pass\n<=90 d', 'pass\n<=180 d', 'challenge\nlost', 'funded lost\n12 months']; xx = np.arange(len(keys)); w = .38
for i, v in enumerate(names):
    vals = [summary[v][k] for k in keys]; b = a5.bar(xx + (i - .5) * w, vals, w, color=COL[i], label=SH[i])
    for bb, val in zip(b, vals): a5.text(bb.get_x() + bb.get_width() / 2, val + 1, f'{val:.0f}%', ha='center', fontsize=8)
a5.set_xticks(xx); a5.set_xticklabels(lab, fontsize=8); a5.set_ylim(0, 112)
pk = ['from2022', 'from2025', 'from2026']; xx = np.arange(3)
for i, v in enumerate(names):
    vals = [summary[v]['paths'][k] for k in pk]; b = a6.bar(xx + (i - .5) * w, vals, w, color=COL[i], label=SH[i])
    for bb, val in zip(b, vals): a6.text(bb.get_x() + bb.get_width() / 2, val + 4000, f'${val/1000:,.0f}k', ha='center', fontsize=8)
a6.set_ylim(0, 400000); a6.set_xticks(xx); a6.set_xticklabels(['from 3 Jan 2022', 'from 1 Jan 2025', 'from 1 Jan 2026']); a6.yaxis.set_major_formatter(usd)
a1.set_title('Challenge: % of start days passed by day N\n(0 challenges lost in either version)'); a1.set_xlabel('days from start'); a1.axvline(180, color='#888', ls='--', lw=.8)
a2.set_title('Days to pass, by start date'); a2.axhline(180, color='#888', ls='--', lw=.8)
a3.set_title('Funded: payouts received (median; band 10-90%)\n0 funded accounts lost in either version'); a3.set_xlabel('months funded'); a3.yaxis.set_major_formatter(usd)
a4.set_title('Profile stream since 2022 (cumulative R, 0.5% = 1R)'); a5.set_title('Pass rate and losses\n(1,030 weekday starts, 3 Jan 2022 -> 15 Dec 2025)')
a6.set_title('One account from a fixed date: net after fees\n(to 15 Dec 2026; 1 challenge, 0 losses in every case)')
for a in ax.ravel(): a.grid(alpha=.25); a.legend(fontsize=7.5, loc='upper left')
a4.legend(fontsize=7.5, loc='lower right'); a6.legend(fontsize=7.5, loc='upper right')
fig.suptitle('FTMO 1-Step $100k, guard as installed, 0.5% both phases, payout every 30 days - FTMO prices (Dukascopy-stitched US100 before Sep 2021), in-sample simulation', fontsize=12)
fig.tight_layout(); fig.savefig(H / 'COMPARE.png', dpi=105); (H / 'COMPARE_SUMMARY.json').write_text(json.dumps(summary, indent=1)); print(json.dumps(summary, indent=1))
