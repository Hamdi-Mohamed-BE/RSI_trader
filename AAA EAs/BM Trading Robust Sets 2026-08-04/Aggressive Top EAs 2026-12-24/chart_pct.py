"""2026-12-24 owner: "show me 2 more side by side graphs on return %". Same replay as study.py chart (installed guard at 2.8% vs no guard, 2020-01-01 -> 2026-12-15) but
NO GUARD panel = COMPOUNDING (0.5% of the current balance, as the no-guard build sizes), $100k start, no withdrawals. GUARDED panel = fixed $100k sizing (0.5% = $500): the guard's daily
reserve / best-day cap are % of the FTMO account size, so letting the balance compound to 5x blocked almost every entry (first run, an artefact: no FTMO account compounds, rewards are
withdrawn). Both keep trading after an FTMO limit is touched (first touch marked).
Return % on a log scale. Panel 1 guarded, panel 2 no guard; CUR vs AGG. Run from AAA EAs/EA store: uv run --with numpy --with matplotlib python chart_pct.py"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as mdates
H = Path(__file__).resolve().parent; B = H.parent
src = (B / 'Best 1-Step Last Week 2026-12-20/week.py').read_text(encoding='utf-8')
pairs = [("    cands = [c for c in json.loads((H / 'INPUTS-WEEK.json').read_text())['candidates'] if A <= c['op'] < Z]", "    cands = [c for c in json.loads(SRCF.read_text())['candidates'] if A <= c['op'] < Z]"),
         ('        if failed: break\n', ''), ('+ risk > 0.025 * bal + 1e-7', '+ risk > 0.025 * bal + 1e-7'),
         ("        if e <= anchor - 0.03 * C + 1e-8: failed = dict(kind='daily 3%', t=t, equity=round(e, 2))\n        elif e <= hwm - 0.10 * C + 1e-8: failed = dict(kind='trailing 10%', t=t, equity=round(e, 2))",
          "        if failed is None and e <= anchor - 0.03 * C + 1e-8: failed = dict(kind='daily 3%', t=t, equity=round(e, 2))\n        elif failed is None and e <= hwm - 0.10 * C + 1e-8: failed = dict(kind='trailing 10%', t=t, equity=round(e, 2))")]
for a, b in pairs: assert src.count(a) == 1, a[:60]; src = src.replace(a, b)
# guard limits that are % of the account size (daily reserve / latch / best-day cap) are kept on the starting size C as the guard does; 2.5 -> 2.8
n = src.count('0.025 * C'); assert n == 2, n   # guard 2.5% (installed again 2026-12-24)
fixed = src
for a, b in [('c = x; lot, why = lots_for(bal, c, guard)', 'c = x; lot, why = lots_for(C, c, guard)'), ('e = eq(); cap = 0.005 * bal', 'e = eq(); cap = 0.005 * C'), ('+ risk > 0.025 * bal + 1e-7', '+ risk > 0.025 * C + 1e-7')]:
    assert fixed.count(a) == 1, a; fixed = fixed.replace(a, b)
code_fixed = compile(fixed.split("if __name__ == '__main__':")[0], 'week_fixed', 'exec')
code = compile(src.split("if __name__ == '__main__':")[0], 'week_pct', 'exec'); res = {}; summ = {}
M = (datetime(2026, 12, 15) - datetime(2020, 1, 1)).days / 30.4375
for name in ('CUR', 'AGG'):
    for guard in (True, False):
        G = dict(__name__='wk', __file__=str(B / 'Best 1-Step Last Week 2026-12-20/week.py')); sys.argv = ['x', '2020-01-01']; exec(code_fixed if guard else code, G)
        G['A'] = datetime(2020, 1, 1, tzinfo=G['PR']).timestamp(); G['Z'] = datetime(2026, 12, 15, tzinfo=G['PR']).timestamp(); G['SRCF'] = H / f'INPUTS-{name}.json'
        G['SPEC']['US500'] = dict(minimum=0.05, step=0.01); res[(name, guard)] = r = G['run'](100000, guard)
        tr = sorted(r['trades'], key=lambda x: x['cl'] or x['op']); eq = 100000 + np.cumsum([x['net'] for x in tr]); pk = np.maximum.accumulate(np.r_[100000, eq])[1:]
        yrs = {}; prev = 100000.0
        for x, e in zip(tr, eq): yrs[datetime.fromtimestamp(x['cl'] or x['op'], timezone.utc).year] = e
        yp = {}; last = 100000.0
        for y in sorted(yrs): yp[y] = round((yrs[y] / last - 1) * 100, 1); last = yrs[y]
        summ[f"{name}_{'guard' if guard else 'noguard'}"] = dict(trades=len(tr), per_month=round(len(tr) / M, 1), per_day=round(len(tr) / M / 21.74, 2), end_balance=round(float(eq[-1])),
            return_pct=round((eq[-1] / 1e5 - 1) * 100, 1), cagr_pct=round(((eq[-1] / 1e5) ** (12 / M) - 1) * 100, 1), max_closed_dd_pct=round(float(((pk - eq) / pk).max() * 100), 1),
            year_pct=yp, blocked=len(r['blocked']), first_ftmo_limit=r['failed'])
        print(name, guard, summ[f"{name}_{'guard' if guard else 'noguard'}"], flush=True)
fig, axes = plt.subplots(1, 2, figsize=(18, 7.5), dpi=120)
for ax, guard in zip(axes, (True, False)):
    for name, col in (('CUR', '#0072B2'), ('AGG', '#D55E00')):
        r = res[(name, guard)]; tr = sorted(r['trades'], key=lambda x: x['cl'] or x['op']); s = summ[f"{name}_{'guard' if guard else 'noguard'}"]
        t = [datetime.fromtimestamp(x['cl'] or x['op'], timezone.utc) for x in tr]; eq = 100000 + np.cumsum([x['net'] for x in tr])
        lab = {'CUR': 'Current profile (12 EAs)', 'AGG': 'Aggressive Top EAs (12 EAs, PF >= 1.2)'}[name]
        ax.plot(t, (eq / 1e5 - 1) * 100 if guard else eq / 1e5 * 100, color=col, lw=2, label=f"{lab}: {s['return_pct']:+,.0f}%  (CAGR {s['cagr_pct']:.0f}%/yr, max closed DD {s['max_closed_dd_pct']}%, {s['per_month']:.0f} trades/month)")
        if r['failed']:
            ft = datetime.fromtimestamp(r['failed']['t'], timezone.utc); fe = np.interp(r['failed']['t'], [x['cl'] or x['op'] for x in tr], eq) / 1e5 * 100 - (100 if guard else 0)
            ax.plot([ft], [fe], marker='x', color=col, ms=11, mew=3); ax.annotate(f"first FTMO limit touch ({r['failed']['kind']}) {ft:%Y-%m-%d}", (ft, fe), xytext=(8, -14), textcoords='offset points', color=col, fontsize=8)
    if guard: ax.set_ylabel('Return % of the \$100k start (fixed \$500 per trade, no compounding)')
    else:
        ax.set_yscale('log'); ax.set_yticks([100, 200, 500, 1000, 10000, 100000, 1000000]); ax.set_yticklabels(['0%', '+100%', '+400%', '+900%', '+9,900%', '+99,900%', '+999,900%'])
    ax.set_title('GUARDED (installed FTMO 1-Step guard at 2.5%): fixed $100k sizing, as on an FTMO account' if guard else 'NO GUARD: 0.5% of the current balance per trade, compounding (log scale)', fontsize=10, loc='left')
    ax.grid(alpha=0.25, which='both'); ax.legend(loc='upper left', frameon=False, fontsize=9); ax.xaxis.set_major_locator(mdates.YearLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
axes[1].set_ylabel('Account return (log scale), $100k start, no withdrawals')
fig.suptitle('Current profile vs Aggressive Top EAs, return %, 2020-01-01 -> 2026-12-15 (keeps trading after an FTMO limit is touched; x = first touch)', fontsize=11)
fig.tight_layout(); fig.savefig(H / 'SIDE_BY_SIDE_PCT.png', bbox_inches='tight'); (H / 'CHART_PCT.json').write_text(json.dumps(summ, indent=1, default=str), encoding='utf-8'); print('saved')
