"""Owner 2026-12-31: all versions side by side on the older FTMO BTC data too (2017-01-18 -> 2026-12-26; 2017-2019 never used to build or select anything).
Python engine (parity exact on 2020-26) on FTMO BTC M1 2017 -> (CalyxOOS export before 2019-10, zero-spread bars set to that year's median spread). -> VERSIONS_2017.png / VERSIONS_2017.json"""
import json, os, sys
os.environ['BTC_STITCH'] = '1'
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import engine as E
UTC = timezone.utc
V = {'Raw both sides': E.RAW, 'Long only = live EA in Best Plus 16': np.r_[E.RAW[:4], 1, E.RAW[5:]], 'Best structure (failed 2024 check)': np.array([8, 12, 20, 23, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0.])}
col = {'Raw both sides': '#2a6fdb', 'Long only = live EA in Best Plus 16': '#1f9e6e', 'Best structure (failed 2024 check)': '#d9822b'}
out = {}; L = {}
for nm, c in V.items():
    et, rv, *_ = E.run_ledger(c); L[nm] = (et, rv); y = np.array([datetime.fromtimestamp(int(t), UTC).year for t in et]); eq = np.cumsum(rv)
    def st(m):
        v = rv[m]; e = np.cumsum(v); return dict(trades=int(m.sum()), R=round(float(v.sum()), 1), PF=round(float(v[v > 0].sum() / -v[v < 0].sum()), 2), win=round(100 * float((v > 0).mean()), 1),
                                                dd=round(float((np.maximum.accumulate(np.r_[0, e])[1:] - e).max()), 1))
    out[nm] = dict(all=st(np.ones(len(rv), bool)), unseen_2017_2019=st(y <= 2019), since_2020=st(y >= 2020), years={int(k): st(y == k) for k in np.unique(y)})
    print(nm, out[nm]['all'], out[nm]['unseen_2017_2019'], flush=True)
(H / 'VERSIONS_2017.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
import matplotlib; matplotlib.use('Agg'); matplotlib.rcParams['text.parse_math'] = False; import matplotlib.pyplot as plt, matplotlib.dates as md
fig, (ax, bx, cx) = plt.subplots(3, 1, figsize=(14, 11), dpi=140, gridspec_kw=dict(height_ratios=[3, 1.3, 1.4]))
x0 = datetime(2017, 1, 18, tzinfo=UTC); x1 = datetime(2020, 1, 1, tzinfo=UTC)
for a in (ax, bx): a.axvspan(x0, x1, color='#f2e6c9', alpha=0.6, lw=0)
ax.text(datetime(2017, 3, 1, tzinfo=UTC), 0.97, 'never used to build or select (2017-2019)', transform=ax.get_xaxis_transform(), fontsize=9, color='#8a6d1d', va='top')
for nm, (et, rv) in L.items():
    t = [datetime.fromtimestamp(int(q), UTC) for q in et]; e = np.cumsum(rv); a = out[nm]['all']; u = out[nm]['unseen_2017_2019']
    ax.plot(t, e, color=col[nm], lw=1.7, label=f"{nm}: {a['R']:+.1f}R, PF {a['PF']}, {a['trades']} trades, max DD {a['dd']}R  |  2017-19: {u['R']:+.1f}R, PF {u['PF']}")
    bx.plot(t, e - np.maximum.accumulate(np.r_[0, e])[1:], color=col[nm], lw=1.0)
ax.axhline(0, color='#888', lw=0.6); ax.set_ylabel('Cumulative R (1R = initial stop)'); ax.legend(loc='upper left', fontsize=8.5, frameon=False, bbox_to_anchor=(0, 0.93))
ax.set_title('BTC prior-day high / low breakout, all versions, FTMO BTC prices + 0.032%/side commission, 2017-01-18 -> 2026-12-26  (1R = $62.50 on $25k at 0.25%)', fontsize=10.5)
bx.set_ylabel('Drawdown (R)')
yrs = list(range(2017, 2027)); w = 0.27
for k, nm in enumerate(L):
    vals = [out[nm]['years'].get(y, {}).get('R', 0) for y in yrs]; cx.bar(np.arange(len(yrs)) + (k - 1) * w, vals, w, color=col[nm])
    for i, v in enumerate(vals): cx.text(i + (k - 1) * w, v + (2 if v >= 0 else -2), f'{v:+.0f}', ha='center', va='bottom' if v >= 0 else 'top', fontsize=6.5)
cx.set_xticks(range(len(yrs))); cx.set_xticklabels([str(y) for y in yrs[:-1]] + ['2026']); cx.axhline(0, color='#888', lw=0.6); cx.set_ylabel('R per year')
for a in (ax, bx): a.xaxis.set_major_locator(md.YearLocator()); a.xaxis.set_major_formatter(md.DateFormatter('%Y'))
for a in (ax, bx, cx):
    for s_ in ('top', 'right'): a.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(H / 'VERSIONS_2017.png'); print('saved')
