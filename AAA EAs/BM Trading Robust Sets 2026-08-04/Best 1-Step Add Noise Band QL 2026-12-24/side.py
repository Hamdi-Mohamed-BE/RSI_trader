"""Noise Band vs Nasdaq Efficiency Breakout side by side (profile lanes, 2020-01-01 -> 2026-12-15). Run from AAA EAs/EA store with numpy + matplotlib."""
import importlib.util, json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py'); ST = importlib.util.module_from_spec(s); s.loader.exec_module(ST)
BD, base, cs, st, com = ST.lane(); L = {'Noise Band': sorted(cs, key=lambda c: c['op']), 'Efficiency Breakout': sorted([c for c in base['candidates'] if c['ea'] == 'viewer-ndq-nx'], key=lambda c: c['op'])}
W = {'2020-23 dev': ('2020-01-01', '2023-12-15'), '2024 val': ('2023-12-15', '2024-12-15'), '2025-26 OOS': ('2024-12-15', '2026-12-15'), 'last 12 m': ('2025-12-15', '2026-12-15')}
ep = lambda d: datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()  # noqa: E731
out = {}
for k, v in L.items():
    r = np.array([BD.R(c) for c in v]); eq = np.cumsum(r); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()); mo = (base['year_end_exclusive_epoch'] - base['year_begin_epoch']) / 86400 / 30.4375
    yr = defaultdict(float)
    for c, x in zip(v, r): yr[datetime.fromtimestamp(c['op'], timezone.utc).year] += x
    wins, losses = r[r > 0], r[r < 0]; hold = np.mean([((c['cl'] or c['op']) - c['op']) / 3600 for c in v])
    o = dict(trades=len(r), per_month=round(len(r) / mo, 1), per_day=round(len(r) / mo / 21.74, 2), R=round(float(r.sum()), 1), PF=round(float(wins.sum() / -losses.sum()), 2), win=round(float((r > 0).mean() * 100), 1),
             avg_win=round(float(wins.mean()), 2), avg_loss=round(float(losses.mean()), 2), dd=round(dd, 1), r_dd=round(float(r.sum()) / dd, 2), hold_h=round(float(hold), 1),
             best_trade=round(float(r.max()), 2), worst_trade=round(float(r.min()), 2), years={y: round(x, 1) for y, x in sorted(yr.items())})
    for w, (a, b) in W.items():
        x = np.array([BD.R(c) for c in v if ep(a) <= c['op'] < ep(b)]); o[w] = round(float(x.sum()), 1)
    out[k] = o
dn = {k: defaultdict(float) for k in L}
for k, v in L.items():
    for c in v: dn[k][datetime.fromtimestamp(c['op'], timezone.utc).date()] += BD.R(c)
days = sorted(set(dn['Noise Band']) | set(dn['Efficiency Breakout'])); a = np.array([dn['Noise Band'].get(d, 0) for d in days]); b = np.array([dn['Efficiency Breakout'].get(d, 0) for d in days])
both = [d for d in days if d in dn['Noise Band'] and d in dn['Efficiency Breakout']]; same = sum(1 for d in both if np.sign(dn['Noise Band'][d]) == np.sign(dn['Efficiency Breakout'][d]))
out['overlap'] = dict(daily_corr=round(float(np.corrcoef(a, b)[0, 1]), 2), days_nb=len(dn['Noise Band']), days_neb=len(dn['Efficiency Breakout']), days_both=len(both), both_same_result=same,
                      both_lose_days=sum(1 for d in both if dn['Noise Band'][d] < 0 and dn['Efficiency Breakout'][d] < 0))
(H / 'SIDE.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(11, 5.5), dpi=130)
for k, col in (('Noise Band', '#d6336c'), ('Efficiency Breakout', '#37b24d')):
    v = L[k]; ax.plot([datetime.fromtimestamp(c['cl'] or c['op'], timezone.utc) for c in v], np.cumsum([BD.R(c) for c in v]), color=col, lw=2.2, label=f"{k}  {out[k]['R']:+.0f}R, PF {out[k]['PF']}, DD {out[k]['dd']}R")
ax.axhline(0, color='#adb5bd', lw=0.8); ax.grid(alpha=0.25); ax.set_ylabel('Cumulative R'); ax.legend(loc='upper left', frameon=False)
ax.set_title('Nasdaq Noise Band vs Nasdaq Efficiency Breakout, 2020-01-01 -> 2026-12-15 (profile lanes, costs, weekend / holiday flat)', fontsize=10); fig.tight_layout(); fig.savefig(H / 'SIDE.png')
