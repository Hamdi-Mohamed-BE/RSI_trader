"""2026-12-21 owner: "show it to me vs all nadsaq eas in one graph" - every USTEC EA of the current Best 1-Step build (S_3WG stream, 2020-01-01 -> 2026-12-15, 0.5% each), cumulative R."""
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent; cs = json.loads((H.parent / 'Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json').read_text())['candidates']
NAME = {'viewer-ndq-nx': 'Nasdaq Efficiency Breakout', 'overnight-bias-orb': 'Overnight Bias ORB', 'nasdaq-5m-candle-momentum': 'Nasdaq 5M Momentum', 'twin-mom': 'Morning Momentum',
        'orb-volume-profile-volume-confirmed': 'ORB VP Volume Confirmed', 'us100-selective-orb-v3': 'US100 Selective ORB V3'}
by = defaultdict(list)
for c in cs:
    if c['ea'] in NAME: by[c['ea']].append(c)
fig, ax = plt.subplots(figsize=(12, 6), dpi=130); out = {}; COL = ['#2a78d6', '#e0732b', '#2e9e5b', '#8a52c9', '#c43b5a', '#7a7a7a']
for i, ea in enumerate(sorted(by, key=lambda e: -sum((c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk'] for c in by[e]))):
    x = sorted(by[ea], key=lambda c: c['cl']); R = [(c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk'] for c in x]
    s = pk = dd = 0; cum = []
    for r in R: s += r; cum.append(s); pk = max(pk, s); dd = max(dd, pk - s)
    t = [datetime.fromtimestamp(c['cl'], timezone.utc) for c in x]; m = (datetime(2026, 12, 15, tzinfo=timezone.utc) - datetime(2020, 1, 1, tzinfo=timezone.utc)).days / 30.44
    p = sum(r for r in R if r > 0); n = -sum(r for r in R if r < 0)
    out[NAME[ea]] = dict(trades=len(R), per_month=round(len(R) / m, 1), per_day=round(len(R) / (m * 21.75), 2), total_r=round(s, 1), pf=round(p / n, 2), win=round(100 * sum(r > 0 for r in R) / len(R), 1), max_dd_r=round(dd, 1))
    ax.plot(t, cum, color=COL[i], lw=2.6 if ea == 'viewer-ndq-nx' else 1.6, label=f"{NAME[ea]}  +{s:.0f}R, PF {p / n:.2f}, {len(R) / m:.1f}/month, DD {dd:.0f}R")
ax.set_title('All US100 EAs in the current Best 1-Step build - cumulative R since 2020 (0.5% each, weekend flat)', fontsize=11)
ax.set_ylabel('Cumulative R'); ax.grid(alpha=.25); ax.axhline(0, color='#888', lw=.8); ax.legend(loc='upper left', fontsize=9, frameon=False)
fig.tight_layout(); fig.savefig(H / 'ALL_NASDAQ_R_SINCE_2020.png'); print(json.dumps(out, indent=1))
