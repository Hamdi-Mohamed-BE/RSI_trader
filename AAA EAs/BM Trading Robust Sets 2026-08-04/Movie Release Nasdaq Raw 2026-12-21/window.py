"""2026-12-21 owner: "buy it 1 day before and close at the end of one day after". Variant W: buy the 09:30 NY open of the last trading day BEFORE the release date,
sell the 16:00 close of the first trading day AFTER it (holds the release day when the market is open; holiday releases now count too). Same bars, spread, movie list and 1R = 1% move as study.py.
Overnight CFD swap NOT included (2-4 nights per trade). Control: the same window around every other calendar date with the same weekday; p = 20,000 weekday-matched draws."""
import importlib.util, json
from datetime import date, datetime, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py')
import builtins; src = (H / 'study.py').read_text(encoding='utf-8'); src = src[:src.index("MV = json.loads")]; g = {'__file__': str(H / 'study.py'), '__name__': 'w'}; exec(compile(src, 'study.py', 'exec'), g)
days, CLOSED = g['days'], g['CLOSED']
T = sorted(k for k, v in days.items() if k not in CLOSED and 'o' in v and 'c' in v and v['c'][2] >= 779)
O = {k: days[k]['o'] for k in T}; Cl = {k: days[k]['c'] for k in T}


def win(d):
    i = np.searchsorted(np.array(T, dtype='datetime64[D]'), np.datetime64(d)); a = i - 1; b = i + 1 if i < len(T) and T[i] == d else i
    if a < 0 or b >= len(T): return None
    o, so = O[T[a]]; c, sc, _ = Cl[T[b]]; return T[a], T[b], 100 * (c - o - (so + sc) * 0.5 * 0.01) / o


MV = json.loads((H / 'movies.json').read_text(encoding='utf-8')); rel = {}
for y, L in MV.items():
    if y.startswith('_'): continue
    for n, ds in L:
        d = date.fromisoformat(ds); w = win(d)
        if w: rel.setdefault(d, [[], w])[0].append(n)
rd = sorted(rel); x = np.array([rel[d][1][2] for d in rd])
cal = [T[0] + timedelta(days=k) for k in range((T[-1] - T[0]).days)]; ctrl = {}
for d in cal:
    if d in rel: continue
    w = win(d)
    if w: ctrl.setdefault(d.weekday(), []).append(w[2])
rng = np.random.default_rng(20261221); sims = np.zeros(20000)
for wd in range(7):
    n = sum(d.weekday() == wd for d in rd)
    if n: sims += rng.choice(np.array(ctrl[wd]), (20000, n)).sum(1)
p = float(np.mean(sims / len(rd) >= x.mean()))
def st(a): a = np.asarray(a); return dict(trades=len(a), mean_pct=round(float(a.mean()), 3), median_pct=round(float(np.median(a)), 3), win_pct=round(100 * float(np.mean(a > 0)), 1), total_r=round(float(a.sum()), 1), pf=round(float(a[a > 0].sum() / -a[a < 0].sum()), 2), worst=round(float(a.min()), 2), best=round(float(a.max()), 2))
allc = np.concatenate([np.array(v) for v in ctrl.values()]); fri = np.array(ctrl[4])
yrs = {y: st([rel[d][1][2] for d in rd if d.year == y]) for y in sorted({d.year for d in rd})}
out = dict(release_windows=st(x), control_all_dates=st(allc), control_friday_releases=st(fri), p_vs_same_weekday=round(p, 4), years=yrs,
           same_day_version_for_reference=json.loads((H / 'RESULTS.json').read_text())['release_days'],
           per_trade=[(str(d), ' + '.join(rel[d][0]), str(rel[d][1][0]), str(rel[d][1][1]), round(rel[d][1][2], 2)) for d in rd])
(H / 'RESULTS_WINDOW.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps({k: v for k, v in out.items() if k != 'per_trade'}, indent=1))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt  # noqa: E702
f, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw=dict(width_ratios=[2, 1]))
a1.plot([datetime(d.year, d.month, d.day) for d in rd], np.cumsum(x), color='#2a62c9', lw=2, marker='o', ms=3, label=f'Day before -> day after release: {x.sum():+.1f}R ({len(x)} trades)')
a1.set_title('Buy USTEC at the open the day before a big release, sell at the close the day after (1R = 1% move, after spread, no swap)', loc='left', fontsize=9.5); a1.set_ylabel('Cumulative R'); a1.axhline(0, color='#555', lw=.6); a1.legend(frameon=False)
a2.hist(sims / len(rd), 60, color='#bbbbbb'); a2.axvline(x.mean(), color='#2a62c9', lw=2, label=f'release windows {x.mean():+.3f}%/trade'); a2.set_title(f'Same windows on random dates (p = {p:.2f})', loc='left', fontsize=10); a2.legend(frameon=False)
for a in (a1, a2): a.grid(alpha=.25, axis='y'); [a.spines[z].set_visible(False) for z in ('top', 'right')]
f.tight_layout(); f.savefig(H / 'BALANCE_WINDOW.png', dpi=120)
