"""Owner 2026-12-29: 'show me side by side gold range breakout and gold night flow'. Same basis: Exness XAUUSD.exm1 native Model 1 runs of the package EX5s
(Live Profile 10K run.py), 2020-01-01 -> 2026-12-19, weekend / holiday flat applied (lanes.py). R per trade; % = 1% risk compounding from $10k. -> GOLD_PAIR.json / graphs/GOLD_PAIR.png"""
import gzip, json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
H = Path(__file__).resolve().parent; matplotlib.rcParams['text.parse_math'] = False
L = json.loads(gzip.open(H / 'lanes.json.gz', 'rt', encoding='utf-8').read()); S = json.loads((H / 'EA_STATS.json').read_text())
K = {'range-breakout-gold': 'Gold Range Breakout', 'gold-nightfollow-b': 'Gold NightFollow B'}; COL = {'range-breakout-gold': '#2a6fdb', 'gold-nightfollow-b': '#e07b00'}
T0, T1 = datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp(), datetime(2026, 12, 19, tzinfo=timezone.utc).timestamp()
dt = lambda t: datetime.fromtimestamp(t, timezone.utc)
out = {}; daily = {}
fig, ax = plt.subplots(2, 2, figsize=(15, 9)); a1, a2, a3, a4 = ax.ravel()
for k, name in K.items():
    cs = sorted([c for c in L[k] if T0 <= c['op'] < T1], key=lambda c: c['cl'])
    r = np.array([(c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk'] for c in cs]); t = [dt(c['cl']) for c in cs]; cum = np.cumsum(r)
    bal = 10000.0; eq = []; pk = bal; dd = 0.0
    for x in r: bal *= 1 + 0.01 * x; pk = max(pk, bal); dd = max(dd, 1 - bal / pk); eq.append(bal)
    d = defaultdict(float)
    for c, rr in zip(cs, r): d[dt(c['cl']).date()] += rr
    daily[k] = d; m = defaultdict(float)
    for c, rr in zip(cs, r): m[dt(c['cl']).strftime('%Y-%m')] += rr
    st = S[k]; out[k] = dict(name=name, **{x: st['all'][x] for x in ('trades', 'per_month', 'per_day', 'R', 'win', 'PF', 'avg_R', 'avg_win', 'avg_loss', 'maxDD_R', 'R_per_DD')},
                             years_R=st['years'], dev_2020_23_R=st['dev_2020_23']['R'], since_2024_R=st['since_2024']['R'], pct_1pct=round((bal / 10000 - 1) * 100, 1),
                             closed_dd_1pct=round(dd * 100, 1), green_months=f"{sum(v > 0 for v in m.values())}/{len(m)}", worst_month_R=round(min(m.values()), 2), best_month_R=round(max(m.values()), 2))
    a1.plot(t, cum, color=COL[k], lw=1.6, label=f"{name}  {cum[-1]:+.1f}R, PF {st['all']['PF']:.2f}, max DD {st['all']['maxDD_R']:.1f}R")
    a2.plot(t, eq, color=COL[k], lw=1.6, label=f"{name}  ${eq[-1]:,.0f} ({out[k]['pct_1pct']:+.0f}%), closed DD {out[k]['closed_dd_1pct']:.1f}%")
    run = np.maximum.accumulate(cum); a3.fill_between(t, cum - run, 0, color=COL[k], alpha=0.35, label=name)
yrs = sorted(S['range-breakout-gold']['years']); x = np.arange(len(yrs)); w = 0.38
for i, (k, name) in enumerate(K.items()):
    v = [S[k]['years'][y] for y in yrs]; bars = a4.bar(x + (i - 0.5) * w, v, w, color=COL[k], label=name)
    for b, val in zip(bars, v): a4.text(b.get_x() + b.get_width() / 2, val + (0.6 if val >= 0 else -2.2), f'{val:+.1f}', ha='center', fontsize=8)
a4.set_xticks(x); a4.set_xticklabels(yrs); a4.axhline(0, color='#888', lw=0.8)
days = sorted(set(daily['range-breakout-gold']) | set(daily['gold-nightfollow-b']))
va = np.array([daily['range-breakout-gold'].get(d, 0.0) for d in days]); vb = np.array([daily['gold-nightfollow-b'].get(d, 0.0) for d in days])
both = [(daily['range-breakout-gold'][d], daily['gold-nightfollow-b'][d]) for d in days if d in daily['range-breakout-gold'] and d in daily['gold-nightfollow-b']]
out['together'] = dict(daily_corr=round(float(np.corrcoef(va, vb)[0, 1]), 3), shared_days=len(both), same_sign_share=round(sum((p > 0) == (q > 0) for p, q in both) / len(both), 3),
                       combined_R=round(float(va.sum() + vb.sum()), 1), combined_maxDD_R=round(float(np.max(np.maximum.accumulate(np.cumsum(va + vb)) - np.cumsum(va + vb))), 1))
a1.set_title('Cumulative R (each EA alone, 1R = its stop)'); a2.set_title('$10k at 1% risk per trade, compounding (closed balance)'); a3.set_title('Drawdown from the high (R)')
a4.set_title(f"R per year  |  daily corr {out['together']['daily_corr']:.2f}, together {out['together']['combined_R']:+.0f}R / max DD {out['together']['combined_maxDD_R']:.0f}R")
for a in (a1, a2, a3, a4): a.grid(alpha=0.25); a.legend(fontsize=8, loc='upper left')
a2.set_yscale('log'); from matplotlib.ticker import FuncFormatter, NullFormatter; a2.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f'${v:,.0f}')); a2.yaxis.set_minor_formatter(FuncFormatter(lambda v, p: f'${v:,.0f}' if round(v) in (15000, 20000, 25000, 30000, 40000) else '')); fig.suptitle('Gold Range Breakout vs Gold NightFollow B - Exness XAUUSD, native MT5 Model 1, 2020-01-01 -> 2026-12-19 (weekend flat)', fontsize=12)
fig.tight_layout(); (H / 'graphs').mkdir(exist_ok=True); fig.savefig(H / 'graphs/GOLD_PAIR.png', dpi=110)
(H / 'GOLD_PAIR.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
