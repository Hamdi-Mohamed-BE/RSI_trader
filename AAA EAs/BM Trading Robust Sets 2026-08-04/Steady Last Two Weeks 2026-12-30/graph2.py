"""WEEKS.json (Steady 12) + WEEKS-CUR.json (Current 12) -> WEEKS_CUR.png: cumulative R of both ($10k guard run) + Current 12 R per EA per week."""
import json
from datetime import datetime
from zoneinfo import ZoneInfo
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import matplotlib.dates as md
plt.rcParams['text.parse_math'] = False
PR = ZoneInfo('Europe/Prague'); MID = datetime(2026, 12, 28, tzinfo=PR).timestamp()
exec(open('graph.py').read().split('fig, (a1, a2)')[0].split('NICE = ')[1].join(['NICE = ', '']) if False else '')
NICE = {'nasdaq-5m-candle-momentum': 'Nasdaq 5M', 'usdjpy-london-open-momentum': 'USDJPY London', 'overnight-bias-orb': 'Overnight Bias ORB', 'gold-breakout-ql-a': 'Gold Channel Breakout',
        'twin-mom': 'Morning Momentum', 'usdjpy-gotobi': 'USDJPY Gotobi', 'viewer-ndq-nx': 'Nasdaq Efficiency Breakout', 'donchian-scalper': 'Gold Donchian', 'range-breakout-gold': 'Gold Range Breakout',
        'gold-nightfollow-b': 'Gold NightFollow B', 'orb-volume-profile-volume-confirmed': 'ORB VP VC'}
fig, (a1, a2) = plt.subplots(1, 2, figsize=(16, 6.5), gridspec_kw=dict(width_ratios=[1.3, 1]))
for f, nm, col in (('WEEKS-CUR.json', 'Current 12', '#16a085'), ('WEEKS.json', 'Steady 12', '#2a6fdb')):
    tr = sorted(json.load(open(f))['10k_guard']['trades'], key=lambda t: t['cl']); s = 0; y = []
    for t in tr: s += t['R']; y.append(s)
    a1.step([datetime(2026, 12, 21, tzinfo=PR)] + [datetime.fromtimestamp(t['cl'], PR) for t in tr], [0] + y, where='post', color=col, lw=2, label=f'{nm}: {s:+.2f}R, {len(tr)} trades')
a1.axvline(datetime(2026, 12, 28, tzinfo=PR), color='#555', ls='--', lw=1); a1.axhline(0, color='#333', lw=0.7); a1.set_ylim(top=1.4)
a1.text(datetime(2026, 12, 21, 6, tzinfo=PR), 1.1, 'last week (Christmas flat from Thu 24th 12:00 NY)', fontsize=9); a1.text(datetime(2026, 12, 28, 3, tzinfo=PR), 1.1, 'this week', fontsize=9)
a1.xaxis.set_major_formatter(md.DateFormatter('%a %d', tz=PR)); a1.set_title('Current 12 vs Steady 12 - cumulative R, $10k FTMO 1-Step guard (Exness prices)'); a1.set_ylabel('R (1R = 0.5% risk)')
a1.legend(loc='lower left'); a1.grid(alpha=0.25)
g = json.load(open('WEEKS-CUR.json'))['10k_guard']['trades']; eas = sorted({t['ea'] for t in g}, key=lambda e: -sum(t['R'] for t in g if t['ea'] == e))
lw = [sum(t['R'] for t in g if t['ea'] == e and t['cl'] < MID) for e in eas]; tw = [sum(t['R'] for t in g if t['ea'] == e and t['cl'] >= MID) for e in eas]; yy = range(len(eas))
a2.barh([i + 0.2 for i in yy], lw, 0.4, color='#7f8c8d', label='last week'); a2.barh([i - 0.2 for i in yy], tw, 0.4, color='#16a085', label='this week')
a2.set_yticks(list(yy)); a2.set_yticklabels([NICE.get(e, e) for e in eas]); a2.invert_yaxis(); a2.axvline(0, color='#333', lw=0.7); a2.legend(); a2.set_xlabel('R'); a2.set_title('Current 12 - R per EA'); a2.grid(axis='x', alpha=0.25)
fig.tight_layout(); fig.savefig('WEEKS_CUR.png', dpi=105)
for e, a, b in zip(eas, lw, tw): print(f'{NICE.get(e, e):28s} last {a:+.2f}  this {b:+.2f}  n={sum(1 for t in g if t["ea"] == e)}')
