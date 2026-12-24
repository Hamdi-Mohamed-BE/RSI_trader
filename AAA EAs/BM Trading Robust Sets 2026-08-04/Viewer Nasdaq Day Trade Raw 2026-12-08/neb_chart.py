"""2026-12-21 owner: "show me it's graph on Rs" - Nasdaq Efficiency Breakout (no-trailing version as installed) in the Best 1-Step stream from 2020 (S_3WG of Best 1-Step Add Donchian 2026-12-21)."""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent; cs = json.loads((H.parent / 'Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json').read_text())['candidates']
x = sorted([c for c in cs if c['ea'] == 'viewer-ndq-nx'], key=lambda c: c['cl'])
R = [(c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk'] for c in x]; t = [datetime.fromtimestamp(c['cl'], timezone.utc) for c in x]
cum, s, pk, dd = [], 0, 0, 0
for r in R: s += r; cum.append(s); pk = max(pk, s); dd = max(dd, pk - s)
yr = {}
for d, r in zip(t, R): yr[d.year] = yr.get(d.year, 0) + r
months = (t[-1] - t[0]).days / 30.44; p = sum(r for r in R if r > 0); n = -sum(r for r in R if r < 0)
st = dict(trades=len(R), per_month=round(len(R) / months, 1), per_day=round(len(R) / (months * 21.75), 2), total_r=round(s, 1), pf=round(p / n, 2), win=round(100 * sum(r > 0 for r in R) / len(R), 1), max_dd_r=round(dd, 1), years={k: round(v, 1) for k, v in yr.items()})
fig, ax = plt.subplots(figsize=(11, 5), dpi=130); ax.plot(t, cum, color='#2a78d6', lw=2)
ax.set_title(f"Nasdaq Efficiency Breakout (US100 M5, no trailing) - cumulative R since 2020\n{st['trades']} trades ({st['per_month']}/month, {st['per_day']}/day), +{st['total_r']}R, PF {st['pf']}, win {st['win']}%, worst drop {st['max_dd_r']}R", fontsize=11)
ax.set_ylabel('Cumulative R'); ax.grid(alpha=.25); ax.axhline(0, color='#888', lw=.8)
for y, v in yr.items(): ax.annotate(f"{y}: {v:+.0f}R", (datetime(y, 7, 1, tzinfo=timezone.utc), 0), xytext=(0, -2), textcoords='offset points', ha='center', va='top', fontsize=8, color='#555')
ax.set_ylim(bottom=-25); fig.tight_layout(); fig.savefig(H / 'NEB_R_SINCE_2020.png'); print(json.dumps(st))
