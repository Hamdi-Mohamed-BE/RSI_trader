"""2000 extension (RULES2000.md): env TS_PRICES=prices2000 TS_BACKFILL=1 TS_FROM=1999-01-04. 1) yearly top-6 check lists, 2) top 1 / 3 / 5 monthly + top 3 W/Q/Y, vs SPY / QQQ,
2000-01-03 -> latest. -> RESULTS2000.json, RAW2000.png, FREQ2000.png"""
import json
from pathlib import Path
import numpy as np, pandas as pd
import engine as E
H = Path(__file__).resolve().parent; D = E.load(); days = D['days']; tk = D['ticks']; out = dict(check={}); curves = {}
for y in range(2000, 2027):
    i = int(np.searchsorted(days, pd.Timestamp(f'{y}-01-03'))); mc = np.where(D['MEM'][i] & np.isfinite(D['MC'][i]), D['MC'][i], -1); o = np.argsort(-mc)[:6]
    out['check'][y] = [(tk[j], round(mc[j] / 1e9)) for j in o]; print(y, out['check'][y], flush=True)
S, END = '2000-01-03', '2026-12-31'
runs = {f'Top {n} M': dict(uni='SP500', N=n, upd='M', rank='mcap', exit='hold', filt='none') for n in (1, 3, 5)}
runs.update({f'Top 3 {u}': dict(uni='SP500', N=3, upd=u, rank='mcap', exit='hold', filt='none') for u in ('W', 'Q', 'Y')})
runs['US100 Top 3 M'] = dict(uni='US100', N=3, upd='M', rank='mcap', exit='hold', filt='none')
for k, c in runs.items():
    e, t = E.simulate(c, S, END); s = E.stats(e, t); curves[k] = e
    s['years'] = {str(y): round(100 * (float(e[e.index.year == y].iloc[-1]) / float(e[e.index.year < y].iloc[-1] if (e.index.year < y).any() else e.iloc[0]) - 1), 1) for y in sorted(set(e.index.year))}
    s['holdings_jan'] = {}; out[k] = s; print(k, {x: s[x] for x in ('end_usd', 'total_pct', 'cagr_pct', 'max_dd_pct', 'sharpe', 'trades', 'trades_per_month')}, flush=True)
a = int(np.searchsorted(days, pd.Timestamp(S)))
for b in ('SPY', 'QQQ'):
    s_ = pd.Series(D[b][a:], index=days[a:]); s_ = 300 * s_ / s_.iloc[0]; curves[b] = s_; st = E.stats(s_, [])
    st['years'] = {str(y): round(100 * (float(s_[s_.index.year == y].iloc[-1]) / float(s_[s_.index.year < y].iloc[-1] if (s_.index.year < y).any() else s_.iloc[0]) - 1), 1) for y in sorted(set(s_.index.year))}
    out[b] = st; print(b, {x: st[x] for x in ('end_usd', 'total_pct', 'cagr_pct', 'max_dd_pct', 'sharpe')})
(H / 'RESULTS2000.json').write_text(json.dumps(out, indent=1, default=str))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
def plot(keys, fn, title):
    fig, ax = plt.subplots(figsize=(13, 6), dpi=140)
    for k, c, ls in keys:
        e = curves[k]; s = out[k]; ax.plot(e.index, e / e.iloc[0], color=c, lw=1.1 if ls == '--' else 1.8, ls=ls, label=f"{k}: x{e.iloc[-1] / e.iloc[0]:.1f} ({s['total_pct']:+.0f}%)  CAGR {s['cagr_pct']}%  max DD {s['max_dd_pct']}%")
    ax.set_yscale('log'); ax.set_ylabel('Growth of $1 (log scale, dividends reinvested)'); ax.axhline(1, color='#bbb', lw=0.6); ax.legend(frameon=False, fontsize=8, loc='upper left'); ax.set_title(title)
    for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
    fig.tight_layout(); fig.savefig(H / fn)
plot([('Top 1 M', '#d4a017', '-'), ('Top 3 M', '#2a6fdb', '-'), ('Top 5 M', '#27ae60', '-'), ('QQQ', '#555', '--'), ('SPY', '#999', '--')], 'RAW2000.png', 'Top stocks by market cap (S&P 500), monthly, buy and hold, 2000 -> now')
plot([('Top 3 W', '#c0392b', '-'), ('Top 3 M', '#2a6fdb', '-'), ('Top 3 Q', '#27ae60', '-'), ('Top 3 Y', '#d4a017', '-'), ('QQQ', '#555', '--'), ('SPY', '#999', '--')], 'FREQ2000.png', 'Top 3 by market cap: weekly / monthly / quarterly / yearly update, 2000 -> now')
