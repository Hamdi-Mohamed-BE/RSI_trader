"""2026-12-21 owner: "can investigate it further?" - the release-day idea on an OBJECTIVE list (movies_mojo.json: Box Office Mojo top 12 worldwide per year, US release dates),
fixed before running. Same trade as study.py (buy the 09:30 NY open, sell the 16:00 close on the US release date, spread paid, 1R = 1% move), from 2020-01-01. Dates that are not
cash-session days are skipped (counted). Sets: ALL (every film with a US date), H (Hollywood studio films), TOP5 (worldwide rank 1-5 of each year), REST (H rank 6-12).
Controls: p_weekday = random non-release days with the same weekday mix; p_season = random non-release days with the same weekday AND same calendar month mix (big releases cluster
in May-July and Nov-Dec). 20,000 draws, seed 20261221. Also: the next trading day after the release (does the move continue?) and the day before."""
import json
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; src = (H / 'study.py').read_text(encoding='utf-8'); g = {'__file__': str(H / 'study.py'), '__name__': 's2'}; exec(compile(src[:src.index('MV = json.loads')], 'study.py', 'exec'), g)
R = g['R']; T = sorted(R); idx = {d: i for i, d in enumerate(T)}
F = json.loads((H / 'movies_mojo.json').read_text(encoding='utf-8'))['films']
def pick(f): return [x for x in F if x[4] and f(x)]
SETS = {'ALL': pick(lambda x: True), 'H': pick(lambda x: x[5] == 'H'), 'TOP5': pick(lambda x: x[1] <= 5), 'REST': pick(lambda x: x[5] == 'H' and x[1] > 5)}
rng = np.random.default_rng(20261221)
def st(a): a = np.asarray(a); return dict(days=len(a), mean_pct=round(float(a.mean()), 3), win_pct=round(100 * float(np.mean(a > 0)), 1), total_r=round(float(a.sum()), 1), pf=round(float(a[a > 0].sum() / -a[a < 0].sum()), 2) if (a < 0).any() else None)
def pval(days, vals, key):
    excl = set(days); pool = defaultdict(list)
    for d in T:
        if d not in excl: pool[key(d)].append(R[d][1])
    sims = np.zeros(20000)
    for k, n in defaultdict(int, {k: sum(key(d) == k for d in days) for k in {key(d) for d in days}}).items(): sims += rng.choice(np.array(pool[k]), (20000, n)).sum(1)
    return round(float(np.mean(sims / len(days) >= np.mean(vals))), 4)
out = {}
for name, L in SETS.items():
    ds = sorted({date.fromisoformat(x[4]) for x in L}); traded = [d for d in ds if d in R]; skipped = [str(d) for d in ds if d not in R]
    v = [R[d][1] for d in traded]
    nxt = [R[T[idx[d] + 1]][1] for d in traded if idx[d] + 1 < len(T)]; prv = [R[T[idx[d] - 1]][1] for d in traded if idx[d] > 0]
    yrs = {y: st([R[d][1] for d in traded if d.year == y]) for y in sorted({d.year for d in traded})}
    out[name] = dict(films=len(L), release_dates=len(ds), traded=st(v), skipped=skipped, p_weekday=pval(traded, v, lambda d: d.weekday()), p_season=pval(traded, v, lambda d: (d.weekday(), d.month)),
                     day_after=st(nxt), day_before=st(prv), weekdays=dict(sorted(defaultdict(int, {k: sum(d.weekday() == k for d in traded) for k in range(5)}).items())), years=yrs)
    print(name, json.dumps({k: out[name][k] for k in ('films', 'release_dates', 'traded', 'p_weekday', 'p_season', 'day_after', 'day_before', 'weekdays')}))
    print('   years', {y: (s['days'], s['total_r']) for y, s in yrs.items()}, 'skipped', skipped)
mem = set(); MV = json.loads((H / 'movies.json').read_text(encoding='utf-8'))
for y, L in MV.items():
    if not y.startswith('_'): mem |= {d for _, d in L}
moj = {x[4] for x in F if x[4]}; out['overlap_with_memory_list'] = dict(memory=len(mem), mojo=len(moj), both=len(mem & moj), only_memory=sorted(mem - moj), only_mojo=sorted(moj - mem))
print(json.dumps(out['overlap_with_memory_list']))
(H / 'RESULTS_MOJO.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt  # noqa: E702
f, a = plt.subplots(figsize=(11, 5))
for name, col in (('ALL', '#2a62c9'), ('H', '#d97a00'), ('TOP5', '#2e9e5b')):
    ds = sorted(d for d in {date.fromisoformat(x[4]) for x in SETS[name]} if d in R); y = np.cumsum([R[d][1] for d in ds])
    a.plot([datetime(d.year, d.month, d.day) for d in ds], y, color=col, lw=1.9, marker='o', ms=2.5, label=f"{ {'ALL': 'All top-12 films', 'H': 'Hollywood films only', 'TOP5': 'Top 5 of each year'}[name]}: {y[-1]:+.1f}R, {len(ds)} days, p {out[name]['p_season']:.2f} (season-matched)")
a.set_title('Release day, Box Office Mojo list: buy USTEC at the 09:30 NY open, sell at the close (1R = 1% move, after spread)', loc='left', fontsize=10); a.set_ylabel('Cumulative R'); a.axhline(0, color='#555', lw=.6); a.legend(frameon=False); a.grid(alpha=.25, axis='y'); [a.spines[z].set_visible(False) for z in ('top', 'right')]
f.tight_layout(); f.savefig(H / 'BALANCE_MOJO.png', dpi=120)
