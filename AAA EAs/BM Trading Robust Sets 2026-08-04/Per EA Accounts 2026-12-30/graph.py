"""Per-EA accounts vs Steady on one account, FTMO 1-Step $100k path 2025-01-01 -> 2026-12-15 (RESULTS.json) -> PER_EA_ACCOUNTS.png"""
import json
from datetime import date, datetime
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import matplotlib.dates as mdates
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; d = json.loads((H / 'RESULTS.json').read_text()); R, P = d['results'], d['pick']
import importlib.util; s = importlib.util.spec_from_file_location('st', H / 'study.py'); M = importlib.util.module_from_spec(s); s.loader.exec_module(M); NAME = M.NAME
rows = sorted(P, key=lambda e: -R[e][P[e]]['main']['net']); D = lambda x: datetime.fromisoformat(x) if x else None
fig = plt.figure(figsize=(22, 14)); gs = fig.add_gridspec(2, 2, width_ratios=[1, 1.35], height_ratios=[1.25, 1])
ax = fig.add_subplot(gs[0, 0]); y = np.arange(len(rows))
for i, e in enumerate(rows):
    m = R[e][P[e]]['main']; col = '#2e7d4f' if m['net'] > 0 else '#c0392b'; ax.barh(i, m['net'] / 1000, color=col, height=.7)
    ax.text(max(m['net'], 0) / 1000 + 1, i, f"${m['net']:,}  |  risk {float(P[e]) * 100:.2g}%  |  {m['challenges']} bought, {m['lost_accounts']} lost, {m['payouts']} payouts", va='center', fontsize=8.5)
ax.set_yticks(y, [NAME[e] for e in rows], fontsize=9); ax.invert_yaxis(); ax.set_xlabel('net = payouts - fees ($k), 2025-01-01 -> 2026-12-15'); ax.set_xlim(-8, 175); ax.grid(axis='x', alpha=.25)
tot = {k: sum(R[e][P[e]]['main'][k] for e in rows) for k in ('net', 'paid', 'fees', 'challenges', 'lost_accounts', 'payouts')}; st = R['STEADY']['0.005']['main']
ax.set_title(f"Each EA on its own $100k account: total ${tot['net']:,} on 14 accounts ({tot['challenges']} bought, {tot['lost_accounts']} lost)\n"
             f"Steady on ONE account (0.5%): ${st['net']:,} ({st['challenges']} bought, {st['lost_accounts']} lost, {st['payouts']} payouts)", fontsize=10.5)
ax = fig.add_subplot(gs[0, 1])
for i, e in enumerate(rows + ['STEADY']):
    m = (R[e][P[e]] if e != 'STEADY' else R['STEADY']['0.005'])['main']; yy = i
    for ev in m['events']:
        a, b = D(ev['start']), D(ev['end']) or datetime(2026, 12, 15)
        if ev['what'] == 'challenge':
            ax.plot([a, b], [yy, yy], color='#9aa5b1', lw=5, solid_capstyle='butt')
            if ev['result'] == 'PASSED': ax.plot(b, yy, marker='^', color='#2e7d4f', ms=10)
            elif ev['result'] == 'FAILED': ax.plot(b, yy, marker='X', color='#c0392b', ms=10)
        else:
            ax.plot([a, b], [yy, yy], color='#1f5fa8', lw=5, solid_capstyle='butt')
            if ev['result'] == 'LOST': ax.plot(b, yy, marker='s', color='#c0392b', ms=9)
    for x, v in m['pay_list']: ax.plot(D(x), yy - .32, marker='o', color='#d9822b', ms=3 + v / 3000, alpha=.85)
ax.set_yticks(range(len(rows) + 1), [NAME[e] for e in rows] + ['STEADY (one account, 0.5%)'], fontsize=9); ax.invert_yaxis(); ax.grid(axis='x', alpha=.25)
ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %y'))
ax.set_title('Timeline: grey = challenge, blue = funded\ngreen triangle = passed, red X = challenge failed, red square = funded lost, orange dot = payout (size = $)', fontsize=10)
ax = fig.add_subplot(gs[1, :])
def cum(ms):
    ev = []
    for m in ms:
        ev += [(D(x['start']), -463.0) for x in m['events'] if x['what'] == 'challenge'] + [(D(x), v) for x, v in m['pay_list']]
    ev.sort(); t = [datetime(2025, 1, 1)] + [a for a, _ in ev] + [datetime(2026, 12, 15)]; c = np.cumsum([0] + [b for _, b in ev] + [0]); return t, c
t, c = cum([R[e][P[e]]['main'] for e in rows]); ax.step(t, c / 1000, where='post', color='#2e7d4f', lw=2.2, label=f"14 accounts, one EA each: ${tot['net']:,}")
t, c = cum([st]); ax.step(t, c / 1000, where='post', color='#1f5fa8', lw=2.2, label=f"Steady, one account: ${st['net']:,}")
t, c = cum([st] * 14); ax.step(t, c / 1000, where='post', color='#1f5fa8', lw=1.2, ls='--', label=f"Steady copied on 14 accounts (same $1.4M, cap ignored): ${14 * st['net']:,}")
ax.set_ylabel('cumulative payouts - fees ($k)'); ax.legend(fontsize=10, frameon=False, loc='upper left'); ax.grid(alpha=.25)
ax.set_title('Cash in your pocket over time (fee paid when a challenge is bought, payout when received)', fontsize=10.5)
fig.suptitle('Idea: one FTMO 1-Step $100k account per EA vs Steady on one account - judged on 2025-01-01 -> 2026-12-15 (FTMO prices; each EA risk chosen on 2022-23 only)', fontsize=13)
fig.tight_layout(rect=(0, 0, 1, .965)); fig.savefig(H / 'PER_EA_ACCOUNTS.png', dpi=88)
