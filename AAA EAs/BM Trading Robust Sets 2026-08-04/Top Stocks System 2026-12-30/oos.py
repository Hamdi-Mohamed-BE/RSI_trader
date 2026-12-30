"""After optimize.py: OOS once (2025-01-01 -> 2026-12-31) for the picks + raw MAIN + SPY/QQQ, full 2015-2026 run, Monte Carlo (21-day blocks, 1,000 x 252 days). -> OOS.json, OPT.png"""
import json
from pathlib import Path
import numpy as np, pandas as pd
import engine as E
H = Path(__file__).resolve().parent; O = json.loads((H / 'OPT.json').read_text()); D = E.load(); days = D['days']; out = {}; curves = {}
def fix(c): c = dict(c); c['exit'] = tuple(c['exit']) if isinstance(c['exit'], list) else c['exit']; return c
for uni in ('US100', 'SP500'):
    for lab, c in (('pick', fix(O[uni]['pick']['cfg'])), ('raw', dict(uni=uni, N=3, upd='M', rank='mcap', exit='hold', filt='none'))):
        r = {}
        for w, (a, b) in (('dev', ('2015-01-02', '2024-01-01')), ('val', ('2024-01-01', '2025-01-01')), ('oos', ('2025-01-01', '2026-12-31')), ('full', ('2015-01-02', '2026-12-31'))):
            e, t = E.simulate(c, a, b); r[w] = E.stats(e, t)
            if w == 'full': curves[f'{uni} {lab}'] = e; rr = e.pct_change().dropna().values
        rng = np.random.default_rng(20261230); ends = []; dds = []
        for _ in range(1000):
            path = np.concatenate([rr[s:s + 21] for s in rng.integers(0, len(rr) - 21, 12)]); eq = np.cumprod(1 + path); ends.append(eq[-1] - 1); dds.append(float((1 - eq / np.maximum.accumulate(eq)).max()))
        r['mc_1y'] = dict(p_losing_year=round(100 * float(np.mean(np.array(ends) < 0)), 1), median_return=round(100 * float(np.median(ends)), 1), dd_p95=round(100 * float(np.percentile(dds, 95)), 1))
        r['cfg'] = c; out[f'{uni} {lab}'] = r
for b in ('SPY', 'QQQ'):
    r = {}
    for w, (a, bb) in (('dev', ('2015-01-02', '2024-01-01')), ('val', ('2024-01-01', '2025-01-01')), ('oos', ('2025-01-01', '2026-12-31')), ('full', ('2015-01-02', '2026-12-31'))):
        i, j = np.searchsorted(days, pd.Timestamp(a)), np.searchsorted(days, pd.Timestamp(bb)); s = pd.Series(D[b][i:j], index=days[i:j]); r[w] = E.stats(300 * s / s.iloc[0], [])
        if w == 'full': curves[b] = 300 * s / s.iloc[0]
    out[b] = r
(H / 'OOS.json').write_text(json.dumps(out, indent=1, default=str))
for k, v in out.items(): print(k, {w: (v[w]['cagr_pct'], v[w]['max_dd_pct'], v[w]['mar'], v[w]['trades']) for w in ('dev', 'val', 'oos', 'full')}, v.get('mc_1y'))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, axs = plt.subplots(1, 2, figsize=(15, 5.8), dpi=140, sharey=True)
for ax, uni in zip(axs, ('US100', 'SP500')):
    c = out[f'{uni} pick']['cfg']; ex = c['exit'] if c['exit'] == 'hold' else f"{c['exit'][0]} {c['exit'][1]}"
    for k, col, lab, ls in ((f'{uni} pick', '#c0392b', f"optimised pick: top {c['N']}, {c['rank']}, {ex}, {c['filt']}", '-'), (f'{uni} raw', '#2a6fdb', 'raw: top 3, monthly, market cap, hold', '-'), ('QQQ', '#555', 'QQQ', '--'), ('SPY', '#999', 'SPY', '--')):
        e = curves[k]; f = out[k]['full']; ax.plot(e.index, 100 * (e / e.iloc[0] - 1), color=col, lw=1.8 if ls == '-' else 1.1, ls=ls, label=f"{lab}: {f['total_pct']:+.0f}%  DD {f['max_dd_pct']}%")
    for x, t in (('2024-01-01', 'validation'), ('2025-01-01', 'out of sample')): ax.axvline(pd.Timestamp(x), color='#bbb', lw=0.8, ls=':'); ax.text(pd.Timestamp(x), ax.get_ylim()[1] * 0.02, ' ' + t, fontsize=7, color='#777')
    ax.set_title(f'{uni}: optimised vs raw, 2015 -> now'); ax.legend(frameon=False, fontsize=8, loc='upper left')
    for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
axs[0].set_ylabel('Return % (dividends reinvested)'); fig.tight_layout(); fig.savefig(H / 'OPT.png')
