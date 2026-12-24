"""Charts of the multi-firm results (sim30 MC paths, 1,000 x 36 months, net of fees, 0.5% per EA, payouts every 30 days). -> CHART_*.png"""
from pathlib import Path
import json
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent
FIRMS = [('FTMO_1S', 'FTMO 1-Step'), ('FTMO_2S', 'FTMO 2-Step'), ('FP_STD', 'FundingPips Standard'), ('FP_PRO', 'FundingPips Pro'), ('T5_HS', 'The5ers High Stakes'), ('FN_2S25', 'FundedNext $25k')]
PROF = [('CUR', 'Current 12 EAs', '#3b4a5a'), ('PA', 'Profile A', '#2a6fdb'), ('PB', 'Profile B', '#e08a1e'), ('PC', 'Profile C', '#8e5bd1')]
M = lambda t, p: np.load(H / f'mc_{t}@0.5_{p}.npy')   # noqa: E731
plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False})
# 1. median income per 30 days, grouped by firm
fig, ax = plt.subplots(figsize=(12, 5.2)); x = np.arange(len(FIRMS)); w = 0.2
for i, (p, lab, col) in enumerate(PROF):
    v = [np.median(M(t, p).sum(1)) / 36 for t, _ in FIRMS]; b = ax.bar(x + (i - 1.5) * w, v, w - 0.02, color=col, label=lab)
    for xi, vi in zip(x + (i - 1.5) * w, v): ax.text(xi, vi + 40, f'${vi / 1000:.1f}k', ha='center', fontsize=7, color='#333')
ax.set_xticks(x, [n for _, n in FIRMS]); ax.set_ylabel('Median net income per 30 days ($, one account)'); ax.grid(axis='y', alpha=0.25)
ax.set_title('Income per 30 days by firm (no guard, 0.5% per EA, 36-month Monte Carlo; FundedNext is a \$25k account, others \$100k)'); ax.legend(frameon=False, ncol=4, loc='upper right')
fig.tight_layout(); fig.savefig(H / 'CHART_1_income_by_firm.png', dpi=130); plt.close(fig)
# 2. cumulative income over 36 months per firm (median line + 10-90% band)
fig, axs = plt.subplots(2, 3, figsize=(14, 8), sharey=True); mo = np.arange(1, 37)
for ax, (t, n) in zip(axs.ravel(), FIRMS):
    for p, lab, col in PROF:
        c = np.cumsum(M(t, p), 1) / 1000; ax.plot(mo, np.median(c, 0), color=col, lw=2, label=lab); ax.fill_between(mo, np.percentile(c, 10, 0), np.percentile(c, 90, 0), color=col, alpha=0.10, lw=0)
    ax.set_title(n); ax.grid(alpha=0.25); ax.axhline(0, color='#999', lw=0.7); ax.set_xticks([6, 12, 18, 24, 30, 36])
for ax in axs[:, 0]: ax.set_ylabel('Cumulative net income ($k)')
for ax in axs[1]: ax.set_xlabel('Months after buying the first challenge')
axs[0, 0].legend(frameon=False, loc='upper left'); fig.suptitle('Cumulative income per account by firm: median line, shaded = bad 10% to good 10% of paths', fontsize=11)
fig.tight_layout(); fig.savefig(H / 'CHART_2_cumulative_by_firm.png', dpi=130); plt.close(fig)
# 3. the three-account setups
SET = [('Current (FTMO 1-Step) + A (The5ers) + B (FundingPips Std)', (('FTMO_1S', 'CUR'), ('T5_HS', 'PA'), ('FP_STD', 'PB')), '#1f8a5a'),
       ('A (FTMO 1-Step) + B (The5ers) + C (FundingPips Std)', (('FTMO_1S', 'PA'), ('T5_HS', 'PB'), ('FP_STD', 'PC')), '#2a6fdb'),
       ('Current on all 3 firms (same trades)', (('FTMO_1S', 'CUR'), ('T5_HS', 'CUR'), ('FP_STD', 'CUR')), '#c0392b')]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5.4))
for lab, parts, col in SET:
    S = sum(M(t, p) for t, p in parts); c = np.cumsum(S, 1) / 1000
    a1.plot(mo, np.median(c, 0), color=col, lw=2.2, label=lab); a1.fill_between(mo, np.percentile(c, 10, 0), np.percentile(c, 90, 0), color=col, alpha=0.12, lw=0)
    a2.plot(mo, 100 * (S <= 0).mean(0), color=col, lw=1.8, label=lab)
a1.set_title('Three accounts together: cumulative net income ($k)'); a1.set_xlabel('Months'); a1.grid(alpha=0.25); a1.legend(frameon=False, fontsize=8, loc='upper left')
a2.set_title('Share of paths with no net income in that month (%)'); a2.set_xlabel('Months'); a2.grid(alpha=0.25); a2.set_ylim(0, 100)
fig.tight_layout(); fig.savefig(H / 'CHART_3_three_accounts.png', dpi=130); plt.close(fig)
# 4. stream equity in R (the profiles themselves, closed trades)
fig, ax = plt.subplots(figsize=(12, 5)); B = H.parent.parent
from datetime import datetime, timezone
for p, lab, col in PROF:
    f = {'CUR': B / 'Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json'}.get(p, H.parent / f'INPUTS-{p}NG.json'); D = json.loads(Path(f).read_text(encoding='utf-8'))
    t1 = D['year_end_exclusive_epoch']; cs = sorted(D['candidates'], key=lambda c: c['cl'] or t1)
    r = [(c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk'] for c in cs]
    ax.plot([datetime.fromtimestamp(c['cl'] or t1 - 1, timezone.utc) for c in cs], np.cumsum(r), color=col, lw=1.8, label=f'{lab}: {sum(r):+.0f}R, {len(r):,} trades')
ax.set_ylabel('Cumulative R (every EA 1R per trade)'); ax.grid(alpha=0.25); ax.legend(frameon=False, loc='upper left'); ax.set_title('The profiles themselves, 2020-01 -> 2026-12 (closed trades, costs included)')
fig.tight_layout(); fig.savefig(H / 'CHART_4_profiles_R.png', dpi=130); plt.close(fig); print('ok')
