"""Owner 2026-12-30 "graph comparing week/month/year holds": top 3 by market cap, buy and hold, update weekly / monthly / quarterly / yearly, both universes,
2015-01-02 -> latest, vs SPY / QQQ. Engine = engine.py (parity: monthly must equal raw.py RESULTS_RAW.json). -> FREQ.json, FREQ.png"""
import json
from pathlib import Path
import numpy as np, pandas as pd
import engine as E
H = Path(__file__).resolve().parent; out = {}; curves = {}
for uni in ('US100', 'SP500'):
    for upd in ('W', 'M', 'Q', 'Y'):
        e, t = E.simulate(dict(uni=uni, N=3, upd=upd, rank='mcap', exit='hold', filt='none'), '2015-01-02', '2027-01-01'); k = f'{uni} {upd}'
        out[k] = E.stats(e, t); curves[k] = e; print(k, out[k], flush=True)
D = E.load(); days = D['days']; a = int(np.searchsorted(days, pd.Timestamp('2015-01-02')))
for b in ('SPY', 'QQQ'): s = pd.Series(D[b][a:], index=days[a:]); s = 300 * s / s.iloc[0]; curves[b] = s; out[b] = E.stats(s, [])
(H / 'FREQ.json').write_text(json.dumps(out, indent=1))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, axs = plt.subplots(1, 2, figsize=(15, 5.8), dpi=140, sharey=True)
for ax, uni in zip(axs, ('US100', 'SP500')):
    for upd, c, lab in (('W', '#c0392b', 'weekly'), ('M', '#2a6fdb', 'monthly'), ('Q', '#27ae60', 'quarterly'), ('Y', '#d4a017', 'yearly')):
        e = curves[f'{uni} {upd}']; s = out[f'{uni} {upd}']; ax.plot(e.index, 100 * (e / e.iloc[0] - 1), color=c, lw=1.8, label=f"{lab}: {s['total_pct']:+.0f}%  CAGR {s['cagr_pct']}%  DD {s['max_dd_pct']}%  {s['trades']} trades")
    for bb, c in (('QQQ', '#555'), ('SPY', '#999')): e = curves[bb]; ax.plot(e.index, 100 * (e / e.iloc[0] - 1), color=c, lw=1.1, ls='--', label=f"{bb}: {out[bb]['total_pct']:+.0f}%  DD {out[bb]['max_dd_pct']}%")
    ax.set_title(f'Top 3 by market cap ({uni}), buy and hold, update speed'); ax.legend(frameon=False, fontsize=8, loc='upper left'); ax.axhline(0, color='#bbb', lw=0.6)
    for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
axs[0].set_ylabel('Return % since 2015 (dividends reinvested)'); fig.tight_layout(); fig.savefig(H / 'FREQ.png')
