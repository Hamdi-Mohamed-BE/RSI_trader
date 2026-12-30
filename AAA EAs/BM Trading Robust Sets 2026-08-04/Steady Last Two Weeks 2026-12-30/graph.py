"""WEEKS.json -> WEEKS.png: cumulative R per trade close (10k guard = the live setup) with the week split, + per-EA R per week."""
import json, collections
from datetime import datetime
from zoneinfo import ZoneInfo
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams['text.parse_math'] = False
PR = ZoneInfo('Europe/Prague'); r = json.load(open('WEEKS.json')); MID = datetime(2026, 12, 28, tzinfo=PR).timestamp()
NICE = {'nasdaq-5m-candle-momentum': 'Nasdaq 5M', 'usdjpy-london-open-momentum': 'USDJPY London', 'overnight-bias-orb': 'Overnight Bias ORB', 'gold-breakout-ql-a': 'Gold Channel Breakout',
        'twin-mom': 'Morning Momentum', 'usdjpy-gotobi': 'USDJPY Gotobi', 'viewer-ndq-nx': 'Nasdaq Efficiency Breakout', 'donchian-scalper': 'Gold Donchian', 'range-breakout-gold': 'Gold Range Breakout',
        'xau-rsi-vwap': 'XAU RSI VWAP', 'nq-box-b2': 'NQ Box B2', 'btc-gold-breakout': 'BTC Channel Breakout', 'us100-selective-orb-v3': 'Selective ORB V3', 'orb-volume-profile-volume-confirmed': 'ORB VP VC'}
fig, (a1, a2) = plt.subplots(1, 2, figsize=(16, 6.5), gridspec_kw=dict(width_ratios=[1.3, 1]))
for n, col in (('10k_guard', '#2a6fdb'),):
    tr = sorted(r[n]['trades'], key=lambda t: t['cl']); x = [datetime.fromtimestamp(t['cl'], PR) for t in tr]; y = []; s = 0
    for t in tr: s += t['R']; y.append(s)
    a1.step([datetime(2026, 12, 21, tzinfo=PR)] + x, [0] + y, where='post', color=col, lw=2, label=f"{s:+.2f}R, {len(tr)} trades (guard and no guard took the same trades at $10k)")
a1.axvline(datetime(2026, 12, 28, tzinfo=PR), color='#555', ls='--', lw=1); a1.axhline(0, color='#333', lw=0.7)
a1.text(datetime(2026, 12, 21, 6, tzinfo=PR), 0.25, 'last week (Christmas flat from Thu 24th 12:00 NY)', fontsize=9)
a1.text(datetime(2026, 12, 28, 3, tzinfo=PR), 0.25, 'this week', fontsize=9); a1.set_ylim(top=0.6)
a1.set_title('Steady 12 - cumulative R, Mon 21 Dec -> Wed 30 Dec 13:36 UTC (Exness prices)')
import matplotlib.dates as md; a1.xaxis.set_major_formatter(md.DateFormatter('%a %d', tz=PR)); a1.set_ylabel('R (1R = 0.5% risk)'); a1.legend(loc='lower left'); a1.grid(alpha=0.25)
g = r['10k_guard']['trades']; eas = sorted({t['ea'] for t in g}, key=lambda e: -sum(t['R'] for t in g if t['ea'] == e))
lw = [sum(t['R'] for t in g if t['ea'] == e and t['cl'] < MID) for e in eas]; tw = [sum(t['R'] for t in g if t['ea'] == e and t['cl'] >= MID) for e in eas]
yy = range(len(eas)); a2.barh([i + 0.2 for i in yy], lw, 0.4, color='#7f8c8d', label='last week'); a2.barh([i - 0.2 for i in yy], tw, 0.4, color='#2a6fdb', label='this week')
a2.set_yticks(list(yy)); a2.set_yticklabels([NICE.get(e, e) for e in eas]); a2.invert_yaxis(); a2.axvline(0, color='#333', lw=0.7); a2.legend(); a2.set_xlabel('R')
a2.set_title('R per EA (guard run)'); a2.grid(axis='x', alpha=0.25)
fig.tight_layout(); fig.savefig('WEEKS.png', dpi=105)
