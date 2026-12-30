"""USDJPY Breakout Mixed (merged EA = NYC slot + Daily slot, full risk each) from the native per-slot runs. -> MIXED_USDJPY.json, graphs/MIXED_USDJPY.png"""
import importlib.util, json, os
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; UTC = timezone.utc; os.environ['RUNMOD'] = 'run2.py'
s = importlib.util.spec_from_file_location('cmp', H / 'compare.py'); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
ep = lambda d: datetime.fromisoformat(d).replace(tzinfo=UTC).timestamp()
A, E = ep('2020-01-01'), ep('2026-12-19'); P = dict(dev=(A, ep('2023-12-19')), val=(ep('2023-12-19'), ep('2024-12-19')), oos=(ep('2024-12-19'), E), last12m=(ep('2025-12-19'), E), all=(A, E))
out = {}; series = {}
for feed in ('FTMO', 'EXNESS'):
    L = {k: C.rows(f'usdjpy-breakout-{k}-{feed}', 'USDJPY') for k in ('nyc', 'daily')}
    mix = sorted([dict(t, slot=k) for k, v in L.items() for t in v], key=lambda t: t['op']); series[feed] = mix
    o = {}
    for nm, v in (('NYC', L['nyc']), ('Daily', L['daily']), ('MIXED (both slots)', mix)):
        o[nm] = {p: C.stats(v, a, b) for p, (a, b) in P.items()}
        yrs = defaultdict(float)
        for t in v: yrs[datetime.fromtimestamp(t['op'], UTC).year] += t['R']
        o[nm]['years'] = {y: round(r, 1) for y, r in sorted(yrs.items())}
        dd = defaultdict(float); mm = defaultdict(float)
        for t in v: dd[datetime.fromtimestamp(t['cl'], UTC).date()] += t['R']; mm[datetime.fromtimestamp(t['cl'], UTC).strftime('%Y-%m')] += t['R']
        o[nm]['worst_day_R'] = round(min(dd.values()), 2); o[nm]['best_day_R'] = round(max(dd.values()), 2)
        o[nm]['green_months'] = f"{sum(1 for x in mm.values() if x > 0)}/{len(mm)}"
    dn = defaultdict(float); dd_ = defaultdict(float)
    for t in L['nyc']: dn[datetime.fromtimestamp(t['cl'], UTC).date()] += t['R']
    for t in L['daily']: dd_[datetime.fromtimestamp(t['cl'], UTC).date()] += t['R']
    ks = sorted(set(dn) | set(dd_)); o['daily_corr_nyc_daily'] = round(float(np.corrcoef([dn[k] for k in ks], [dd_[k] for k in ks])[0, 1]), 3)
    days_n = {datetime.fromtimestamp(t['op'], UTC).date(): t['side'] for t in L['nyc']}; days_d = {datetime.fromtimestamp(t['op'], UTC).date(): t['side'] for t in L['daily']}
    both = set(days_n) & set(days_d); o['same_day_trades'] = len(both); o['same_day_same_side_pct'] = round(100 * sum(days_n[d] == days_d[d] for d in both) / max(1, len(both)), 1)
    out[feed] = o
(H / 'MIXED_USDJPY.json').write_text(json.dumps(out, indent=1, default=str))
for feed in out:
    for nm in ('NYC', 'Daily', 'MIXED (both slots)'):
        v = out[feed][nm]; print(feed, nm, {p: {k: v[p].get(k) for k in ('trades', 'per_month', 'per_day', 'R', 'PF', 'win', 'ddR')} for p in ('all', 'dev', 'val', 'oos', 'last12m')}, v['years'], v['worst_day_R'], v['green_months'])
    print(feed, 'corr', out[feed]['daily_corr_nyc_daily'], 'same days', out[feed]['same_day_trades'], 'same side %', out[feed]['same_day_same_side_pct'])
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
matplotlib.rcParams['text.parse_math'] = False
fig, axs = plt.subplots(1, 2, figsize=(20, 6.5), gridspec_kw=dict(width_ratios=[1.8, 1]))
ax = axs[0]
for (a, b), c in ((P['val'], '#f6ecd2'), (P['oos'], '#e3ecf6')): ax.axvspan(datetime.fromtimestamp(a, UTC), datetime.fromtimestamp(b, UTC), color=c, alpha=.8)
f = series['FTMO']
for nm, sel, c, lw in (('NYC slot', 'nyc', '#1f5fa8', 1.3), ('Daily slot', 'daily', '#d9822b', 1.3), ('MIXED (both)', None, 'black', 2.4)):
    v = [t for t in f if sel is None or t['slot'] == sel]; st = out['FTMO']['MIXED (both slots)' if sel is None else ('NYC' if sel == 'nyc' else 'Daily')]['all']
    ax.plot([datetime.fromtimestamp(t['cl'], UTC) for t in v], np.cumsum([t['R'] for t in v]), color=c, lw=lw, label=f"{nm}: {st['trades']} trades ({st['per_month']}/mo), {st['R']:+.1f}R, PF {st['PF']}, win {st['win']}%, DD {st['ddR']}R")
ax.legend(fontsize=9, frameon=False, loc='upper left'); ax.grid(alpha=.25); ax.set_ylabel('cumulative R (0.5% risk = 1R)')
ax.set_title('USDJPY Breakout Mixed on FTMO prices 2020 -> 19 Dec 2026 (beige = validation 2024, blue = OOS 2025-26)', fontsize=10.5)
ax = axs[1]; ys = list(out['FTMO']['MIXED (both slots)']['years']); x = np.arange(len(ys)); w = .38
for off, feed, c in ((-w / 2, 'FTMO', '#1f5fa8'), (w / 2, 'EXNESS', '#9aa4b2')):
    vals = [out[feed]['MIXED (both slots)']['years'].get(y, 0) for y in ys]; ax.bar(x + off, vals, w, color=c, label=f'{feed} prices')
    for xi, vv in zip(x, vals): ax.text(xi + off, vv + (1 if vv >= 0 else -4), f'{vv:+.0f}', ha='center', fontsize=8)
ax.set_xticks(x, ys); ax.axhline(0, color='black', lw=.6); ax.legend(fontsize=9, frameon=False); ax.grid(axis='y', alpha=.25); ax.set_title('Mixed R per year: FTMO vs Exness prices (FTMO 2021 data suspect)', fontsize=10.5)
fig.tight_layout(); fig.savefig(H / 'graphs/MIXED_USDJPY.png', dpi=90)
