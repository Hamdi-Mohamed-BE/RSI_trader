"""2026-12-21 owner idea: "whenever a new big movie is released worldwide, buy the Nasdaq at the open and close it at the end of that day". RAW, quick, Python on bars.
Data: Exness USTEC M1 bars (MT5 export, server clock = UTC), cash session: buy the open of the 09:30 NY bar, sell the close of the 15:59 NY bar (12:59 on early-close days).
Cost: half the 09:30 bar spread + half the 15:59 bar spread (points). Result per day = % move of USTEC; 1R = a 1% move (no stop). Window 2020-01-01 -> last bar.
Controls: every trading day; the same weekdays (a Friday release is compared with Fridays). p = share of 20,000 random draws of non-release days with the SAME weekday mix whose mean >= the release-day mean."""
import json
from datetime import datetime, date, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; NY = ZoneInfo('America/New_York')
b = np.load(B / 'Best 1-Step Since 2019 2026-12-15/bars/USTEC_m1.npy'); t = b[:, 0].astype(np.int64)
ny = [datetime.fromtimestamp(x, timezone.utc).astimezone(NY) for x in t]
days = {}
for i, d in enumerate(ny):
    if d.year < 2020 or d.weekday() > 4: continue
    k = d.date(); m = d.hour * 60 + d.minute
    if m == 570: days.setdefault(k, {})['o'] = (b[i, 1], b[i, 6])
    if 570 <= m < 960: days.setdefault(k, {})['c'] = (b[i, 4], b[i, 6], m)
R = {}
CLOSED = {date(2000, 1, 1), date(2022, 6, 20), date(2023, 6, 19), date(2024, 6, 19), date(2025, 6, 19), date(2026, 6, 19)}   # Juneteenth: US cash market closed, the CFD still quotes
for k, v in days.items():
    if k not in CLOSED and 'o' in v and 'c' in v and v['c'][2] >= 779:
        o, so = v['o']; c, sc, m = v['c']; R[k] = (100 * (c - o) / o, 100 * (c - o - 0.001 * 0 - (so + sc) * 0.5 * 0.01) / o)   # USTEC point = 0.01
MV = json.loads((H / 'movies.json').read_text(encoding='utf-8')); rel = []; skipped = []
for y, L in MV.items():
    if y.startswith('_'): continue
    for n, ds in L:
        dd = date.fromisoformat(ds)
        (rel if dd in R else skipped).append((n, dd))
rd = sorted({d for _, d in rel}); x = np.array([R[d][1] for d in rd]); g = np.array([R[d][0] for d in rd])
rest = [d for d in R if d not in set(rd)]; allx = np.array([R[d][1] for d in R])
byw = {w: np.array([R[d][1] for d in rest if d.weekday() == w]) for w in range(5)}; rng = np.random.default_rng(20261221)
sims = np.zeros(20000)
for w in range(5):
    n = sum(d.weekday() == w for d in rd)
    if n: sims += rng.choice(byw[w], (20000, n)).sum(1)
p = float(np.mean(sims / len(rd) >= x.mean()))
fri = np.array([R[d][1] for d in rest if d.weekday() == 4])
def st(a): return dict(days=len(a), mean_pct=round(float(a.mean()), 3), median_pct=round(float(np.median(a)), 3), win_pct=round(100 * float(np.mean(a > 0)), 1), total_r=round(float(a.sum()), 1), pf=round(float(a[a > 0].sum() / -a[a < 0].sum()), 2))
out = dict(release_days=st(x), release_gross=st(g), all_days=st(allx), non_release_fridays=st(fri), p_vs_same_weekdays=round(p, 4),
           weekdays={['Mon', 'Tue', 'Wed', 'Thu', 'Fri'][w]: sum(d.weekday() == w for d in rd) for w in range(5)},
           years={y: st(np.array([R[d][1] for d in rd if d.year == int(y)])) for y in MV if not y.startswith('_') and any(d.year == int(y) for d in rd)},
           skipped=[(n, str(d), 'no cash session (holiday / weekend) or no data') for n, d in skipped],
           per_day=[(str(d), ' + '.join(n for n, z in rel if z == d), round(R[d][1], 2)) for d in rd], first=str(min(R)), last=str(max(R)))
(H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps({k: v for k, v in out.items() if k != 'per_day'}, indent=1))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt  # noqa: E702
f, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw=dict(width_ratios=[2, 1]))
a1.plot([datetime(d.year, d.month, d.day) for d in rd], np.cumsum(x), color='#2a62c9', lw=2, marker='o', ms=3, label=f'Big-movie release days: {x.sum():+.1f}R ({len(x)} days)')
for s in range(3):
    pick = sorted(rng.choice(len(fri), len(x), replace=False)); a1.plot(range(0), [])
a1.set_title('Buy USTEC at the 09:30 NY open, sell at the 16:00 close (1R = 1% move, after spread)', loc='left', fontsize=10); a1.set_ylabel('Cumulative R'); a1.axhline(0, color='#555', lw=.6); a1.legend(frameon=False)
a2.hist(sims / len(rd), 60, color='#bbbbbb'); a2.axvline(x.mean(), color='#2a62c9', lw=2, label=f'release days {x.mean():+.3f}%/day'); a2.set_title(f'Random same-weekday days (p = {p:.2f})', loc='left', fontsize=10); a2.legend(frameon=False)
for a in (a1, a2): a.grid(alpha=.25, axis='y'); [a.spines[z].set_visible(False) for z in ('top', 'right')]
f.tight_layout(); f.savefig(H / 'BALANCE.png', dpi=120)
