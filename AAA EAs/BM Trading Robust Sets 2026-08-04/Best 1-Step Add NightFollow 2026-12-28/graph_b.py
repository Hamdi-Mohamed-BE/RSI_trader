"""Graph of the stage B profile sims (STEPS.json): 2 profiles x 5 versions x 4 FTMO 1-Step metrics."""
import json
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).parent; S = json.loads((H / 'STEPS.json').read_text())
V = [('base', 'As built'), ('swap_rsi nf-B', 'Swap\nRSI VWAP'), ('add nf-B', 'Add\n(keep all)'), ('swap_sel nf-B', 'Swap\nSelective V3'), ('swap_orbvp nf-B', 'Swap\nORB VP VC')]
M = [('pass_180', 'Challenge passed within 180 days (%)', '{:.1f}%'), ('funded_lost_12m_pct', 'Funded accounts lost within 12 months (%)', '{:.1f}%'),
     ('total_3y_median', 'Funded payouts over 3 years, median ($)', '${:,.0f}'), ('per_month_alive_median', 'Paid per month while alive, median ($)', '${:,.0f}')]
fig, ax = plt.subplots(2, 4, figsize=(18, 8.5))
for i, (p, pn) in enumerate((('CUR', 'Current 12'), ('STD', 'Steady 12'))):
    for j, (m, t, f) in enumerate(M):
        vals = [S[f'{p} {v}']['history']['all starts'][m] for v, _ in V]; a = ax[i, j]
        cols = ['#5b6b7a'] + ['#1f9e6e' if ((v > vals[0]) if m != 'funded_lost_12m_pct' else (v < vals[0])) else ('#9aa6b2' if v == vals[0] else '#d4572a') for v in vals[1:]]
        b = a.bar(range(5), vals, color=cols)
        for k, v in enumerate(vals): a.text(k, v, f.format(v), ha='center', va='bottom', fontsize=7.5)
        a.set_xticks(range(5)); a.set_xticklabels([n for _, n in V], fontsize=7); a.set_title(f'{pn}: {t}', fontsize=9); a.grid(alpha=0.25, axis='y'); a.margins(y=0.15)
fig.suptitle('Gold NightFollow (stage B) in the FTMO 1-Step $100k guarded profiles, 0.5% risk, every weekday start 2022-2025 (green = better than as built, red = worse)', fontsize=11)
fig.tight_layout(); fig.savefig(H / 'PROFILE_SIMS_B.png', dpi=110); print('ok')
