"""Graphs + tables of SIMS.json / the streams: FTMO sims old vs new per profile (guard / no guard) and the 2025-2026 run (stream R curve + FTMO 1-Step path from 2025-01-01)."""
import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).parent; S = json.loads((H / 'SIMS.json').read_text()); UTC = timezone.utc
NAME = {'P16': 'Best Plus 16', 'CUR': 'Current 12', 'STD': 'Steady 12'}
def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']
M = [('pass_180', 'Pass within 180 d (%)', '{:.1f}'), ('lost', 'Challenges lost (%)', '{:.1f}'), ('funded_lost_12m_pct', 'Funded lost within 12 m (%)', '{:.1f}'),
     ('total_3y_median', 'Payouts 3 y, median ($)', '{:,.0f}'), ('per_month_alive_median', '$ per month alive', '{:,.0f}')]
fig, ax = plt.subplots(2, 5, figsize=(21, 8.5))
for gi, guard in enumerate(('guard', 'no guard')):
    for j, (m, t, f) in enumerate(M):
        a = ax[gi, j]; x = np.arange(3)
        for k, (ver, col) in enumerate((('OLD', '#9aa6b2'), ('NEW', '#c9a227'))):
            v = [S[f'{p}_{ver} {guard}']['history']['all starts'].get(m) or 0 for p in NAME]; b = a.bar(x + (k - 0.5) * 0.38, v, 0.38, color=col, label='as built' if ver == 'OLD' else 'new: -RSI VWAP -Selective +NightFollow B')
            for xi, vi in zip(x + (k - 0.5) * 0.38, v): a.text(xi, vi, f.format(vi), ha='center', va='bottom', fontsize=7)
        a.set_xticks(x); a.set_xticklabels(NAME.values(), fontsize=8); a.set_title(f'{guard.upper()}: {t}', fontsize=9); a.grid(alpha=0.25, axis='y'); a.margins(y=0.15)
ax[0, 0].legend(fontsize=7.5, loc='lower left')
fig.suptitle('FTMO 1-Step $100k, 0.5% risk: as built vs new roster (Best Plus 16: 2020-25 starts, Exness-price stream; Current / Steady: 2022-25 starts, FTMO prices)', fontsize=11)
fig.tight_layout(); fig.savefig(H / 'FTMO_SIMS.png', dpi=105)
# 2025-2026 run
fig, ax = plt.subplots(2, 3, figsize=(19, 9)); t0 = datetime(2025, 1, 1, tzinfo=UTC).timestamp(); out = {}
for j, p in enumerate(NAME):
    a = ax[0, j]
    for ver, col in (('OLD', '#5b6b7a'), ('NEW', '#c9a227')):
        cs = sorted([c for c in json.loads((H / f'INPUTS-{p}_{ver}.json').read_text())['candidates'] if c['op'] >= t0 and c['cl']], key=lambda c: c['cl'])
        r = np.array([R(c) for c in cs]); e = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.r_[0, e]) - np.r_[0, e]))
        yr = {y: round(float(sum(R(c) for c in cs if datetime.fromtimestamp(c['op'], UTC).year == y)), 1) for y in (2025, 2026)}
        out[f'{p}_{ver}'] = dict(trades=len(cs), per_month=round(len(cs) / 23.5, 1), R=round(float(r.sum()), 1), PF=round(float(r[r > 0].sum() / -r[r < 0].sum()), 2), dd=round(dd, 1), years=yr)
        a.plot([datetime.fromtimestamp(c['cl'], UTC) for c in cs], e, color=col, lw=1.8, label=f"{'as built' if ver == 'OLD' else 'new'}: {len(cs)} trades, {r.sum():+.0f}R, PF {out[f'{p}_{ver}']['PF']}, DD {dd:.0f}R")
    a.set_title(f'{NAME[p]}: cumulative R, 2025-01-01 -> 2026-12-15 (0.5% per trade, no guard)', fontsize=9.5); a.legend(fontsize=8, loc='upper left'); a.grid(alpha=0.25)
    a = ax[1, j]; lab = []; vals = []; cols = []
    for ver in ('OLD', 'NEW'):
        for guard in ('guard', 'no guard'):
            x = S[f'{p}_{ver} {guard}']['paths']['from2025']; lab.append(f"{'as built' if ver == 'OLD' else 'new'}\n{guard}"); vals.append(x['net']); cols.append('#9aa6b2' if ver == 'OLD' else '#c9a227')
            out[f'{p}_{ver} {guard} path2025'] = {k: x[k] for k in ('challenges', 'failed', 'funded_lost', 'first_pass', 'payouts', 'paid', 'net')}
    bars = a.bar(range(4), vals, color=cols, hatch=['', '//', '', '//'], edgecolor='black')
    for i, (v, ver_g) in enumerate(zip(vals, [('OLD', 'guard'), ('OLD', 'no guard'), ('NEW', 'guard'), ('NEW', 'no guard')])):
        x = out[f'{p}_{ver_g[0]} {ver_g[1]} path2025']; a.text(i, v, f"${v:,.0f}\n{x['challenges']} ch, {x['funded_lost']} funded lost\n{x['payouts']} payouts", ha='center', va='bottom', fontsize=7.5)
    a.set_xticks(range(4)); a.set_xticklabels(lab, fontsize=8); a.set_title(f'{NAME[p]}: FTMO 1-Step $100k path from 2025-01-01, net after fees', fontsize=9.5); a.grid(alpha=0.25, axis='y'); a.margins(y=0.3)
fig.tight_layout(); fig.savefig(H / 'RUN_2025_2026.png', dpi=105); (H / 'REPORT.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
