"""STATS17.json + LANES17.json.gz -> graphs/EA_EQUITY.png (each EA, cumulative R, ordered by % return at 1% risk) and graphs/COMBINED.png (Exness prices)"""
import gzip, json, importlib.util
from datetime import datetime, timezone
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
from matplotlib.ticker import FuncFormatter
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; UTC = timezone.utc; S = json.loads((H / 'STATS17.json').read_text()); L = json.load(gzip.open(H / 'LANES17.json.gz', 'rt'))
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
dt = lambda t: datetime.fromtimestamp(t, UTC)  # noqa: E731
(H / 'graphs').mkdir(exist_ok=True); order = sorted(S, key=lambda k: -S[k]['ret_comp_1pct'])
fig, axs = plt.subplots(5, 3, figsize=(20, 22)); axs = axs.ravel()
for i, k in enumerate(order):
    ax = axs[i]; cs = sorted(L[k], key=lambda c: c['cl'] or c['op']); s = S[k]; t = [dt(c['cl'] or c['op']) for c in cs]; eq = np.cumsum([R(c) for c in cs])
    dk = [j for j, c in enumerate(cs) if c['feed'] == 'dukascopy']
    ax.plot(t, eq, color='#1f5fa8', lw=1.6)
    if dk: ax.plot([t[j] for j in dk], eq[dk], color='#999', lw=1.6); ax.axvspan(t[0], datetime(2019, 7, 16), color='#eee', zorder=0)
    ax.axhline(0, color='#888', lw=.6); ax.grid(alpha=.25)
    ax.set_title(f"#{i + 1} {s['label']} ({s['symbol']}): {s['R']:+.0f}R = {s['ret_comp_1pct']:+,.0f}% at 1%\n{s['trades']} trades ({s['per_month']}/mo), win {s['win']}%, PF {s['PF']}, max DD {s['maxDD_R']}R ({s['maxDD_comp_pct']}%)", fontsize=9.5)
    ax.set_ylabel('cumulative R', fontsize=8)
for ax in axs[len(order):]: ax.axis('off')
axs[13].text(0.02, 0.6, 'Blue = Exness real prices.\nGrey (shaded) = Dukascopy Nasdaq prices before 16 Jul 2019\n(Exness has no Nasdaq / DAX history before then).\nGold + USDJPY EAs: Exness from 2017.\nRelative Strength + DAX box: from Jul 2019 only.\n\n% return = each trade risks 1% of the balance (compounding).\nWeekend / holiday flat applied, Exness commission added.', fontsize=11, va='top')
fig.suptitle('Live Profile (13 EAs) - each EA alone since 2017, ordered by % return at 1% risk per trade', fontsize=14)
fig.tight_layout(rect=(0, 0, 1, .98)); fig.savefig(H / 'graphs' / 'EA_EQUITY.png', dpi=90)
# combined
def comb(cs, risk=0.01):
    cs = sorted(cs, key=lambda c: c['cl'] or c['op']); r = np.array([R(c) for c in cs]); t = [dt(c['cl'] or c['op']) for c in cs]
    bal = np.empty(len(r)); b = 10000.0
    for i, x in enumerate(r): b += min(risk * b, 2500.0) * x; bal[i] = b      # installed cap: max $2,500 risk per trade
    eq = np.cumsum(r); dd = np.max(1 - bal / np.maximum.accumulate(np.r_[10000, bal])[1:]); rdd = np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq)
    return t, eq, bal, r, dd, rdd
ex = [c for k in L for c in L[k] if c['feed'] == 'exness']; allc = [c for k in L for c in L[k]]; t19 = datetime(2019, 7, 16, tzinfo=UTC).timestamp()
V = [('Exness prices only (gold + USDJPY EAs from 2017, Nasdaq + DAX join 16 Jul 2019)', ex, '#1f5fa8'),
     ('All 13 EAs, Exness prices, from 16 Jul 2019', [c for c in ex if c['op'] >= t19], '#2ca02c'),
     ('Nasdaq before Jul 2019 filled with Dukascopy prices', allc, '#999')]
fig, axs = plt.subplots(2, 1, figsize=(17, 12)); info = {}
for lab, cs, col in V:
    t, eq, bal, r, dd, rdd = comb(cs); yrs = {}
    for c in cs: y = dt(c['op']).year; yrs[y] = round(yrs.get(y, 0) + R(c), 1)
    m = (t[-1] - t[0]).days / 30.4375; info[lab] = dict(trades=len(r), per_month=round(len(r) / m, 1), R=round(float(r.sum()), 1), win=round(100 * float((r > 0).mean()), 1),
        PF=round(float(r[r > 0].sum() / -r[r < 0].sum()), 2), maxDD_R=round(float(rdd), 1), end_10k_at_1pct_cap2500=round(float(bal[-1])), maxDD_pct_at_1pct_cap2500=round(100 * float(dd), 1), years=yrs)
    ls = ':' if col == '#999' else '-'
    axs[0].plot(t, eq, color=col, lw=2, ls=ls, label=f"{lab}: {len(r)} trades ({info[lab]['per_month']}/mo), {r.sum():+.0f}R, win {info[lab]['win']}%, PF {info[lab]['PF']}, max DD {rdd:.0f}R")
    axs[1].plot(t, bal, color=col, lw=2, ls=ls, label=f"{lab}: $10k -> ${bal[-1]:,.0f}, max DD {100 * dd:.1f}%")
axs[0].set_ylabel('cumulative R (all EAs together)'); axs[0].legend(fontsize=9, frameon=False, loc='upper left'); axs[0].grid(alpha=.25)
axs[0].set_title('Combined Live Profile, cumulative R', fontsize=11)
axs[1].set_yscale('log'); axs[1].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'${v:,.0f}')); axs[1].legend(fontsize=9, frameon=False, loc='upper left'); axs[1].grid(alpha=.25, which='both')
axs[1].set_title('Combined, $10k, every trade risks 1% of the balance, max $2,500 per trade (installed cap; log scale; 9% open-risk cap and 6% daily stop not modelled)', fontsize=11)
fig.suptitle('Live Profile (13 EAs) combined - Exness real prices since 2017', fontsize=13.5); fig.tight_layout(rect=(0, 0, 1, .97)); fig.savefig(H / 'graphs' / 'COMBINED.png', dpi=95)
(H / 'COMBINED.json').write_text(json.dumps(info, indent=1)); print(json.dumps(info, indent=1))
