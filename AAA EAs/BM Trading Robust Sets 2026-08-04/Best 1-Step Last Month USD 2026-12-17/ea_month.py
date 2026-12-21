"""EA x month breakdown of the funded 12-month runs (GUARD12-W12NG-W12-trades.json): closed trade P&L in $ by close month, trades and blocked entries.
Writes EA_MONTH.csv and EA_MONTH.md."""
import csv, json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; d = json.loads((H / 'GUARD12-W12NG-W12-trades.json').read_text())
NICE = {'nasdaq-5m-candle-momentum': 'Nasdaq 5M', 'viewer-ndq-nx': 'Nasdaq Efficiency Breakout', 'twin-mom': 'Morning Momentum', 'overnight-bias-orb': 'Overnight Bias ORB',
        'us100-selective-orb-v3': 'US100 Selective ORB V3', 'orb-volume-profile-volume-confirmed': 'ORB VP Volume Confirmed', 'usdjpy-london-open-momentum': 'USDJPY London',
        'usdjpy-gotobi': 'USDJPY Gotobi', 'gold-breakout-ql-a': 'Gold Breakout QL', 'ema3': 'EMA3', 'xau-rsi-vwap': 'XAU RSI VWAP', '3-way-gold#930930101': '3 Way Gold (breakout)'}
MON = ['2025-12', '2026-01', '2026-02', '2026-03', '2026-04', '2026-05', '2026-06', '2026-07', '2026-08', '2026-09', '2026-10', '2026-11', '2026-12']
mk = lambda e: datetime.fromtimestamp(e, timezone.utc).strftime('%Y-%m')
T = {}
for n in ('W12NG', 'W12'):
    pnl = defaultdict(float); cnt = defaultdict(int); blk = defaultdict(int)
    for t in d[n]['trade_list']: pnl[(t['ea'], mk(t['cl']))] += t['net']; cnt[(t['ea'], mk(t['cl']))] += 1
    for b in d[n]['blocked_list']: blk[(b['ea'], mk(b['t']))] += 1
    T[n] = (pnl, cnt, blk)
rows = []; md = []
lab = {'W12NG': 'No guard', 'W12': 'With guard', 'DIFF': 'Guard minus no guard'}
for n in ('W12NG', 'W12', 'DIFF'):
    md.append(f"\n### {lab[n]} ($, by close month)\n\n| EA | " + ' | '.join(m[2:] for m in MON) + ' | Total | Trades |\n|' + '---|' * (len(MON) + 3))
    tot_m = defaultdict(float)
    for e, nm in NICE.items():
        if n == 'DIFF': v = [T['W12'][0][(e, m)] - T['W12NG'][0][(e, m)] for m in MON]; tr = sum(T['W12'][1][(e, m)] for m in MON) - sum(T['W12NG'][1][(e, m)] for m in MON)
        else: v = [T[n][0][(e, m)] for m in MON]; tr = sum(T[n][1][(e, m)] for m in MON)
        for m, x in zip(MON, v): tot_m[m] += x
        md.append(f"| {nm} | " + ' | '.join(f'{x:+,.0f}' if abs(x) >= 0.5 else '0' for x in v) + f' | **{sum(v):+,.0f}** | {tr:+d} |' if n == 'DIFF' else f"| {nm} | " + ' | '.join(f'{x:+,.0f}' if abs(x) >= 0.5 else '0' for x in v) + f' | **{sum(v):+,.0f}** | {tr} |')
        rows.append([lab[n], nm] + [round(x, 2) for x in v] + [round(sum(v), 2), tr] + ([sum(T['W12'][2][(e, m)] for m in MON)] if n == 'W12' else ['']))
    md.append('| **All EAs** | ' + ' | '.join(f'**{tot_m[m]:+,.0f}**' for m in MON) + f' | **{sum(tot_m.values()):+,.0f}** | |')
with open(H / 'EA_MONTH.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['version', 'EA'] + MON + ['total', 'trades', 'blocked_by_guard']); w.writerows(rows)
blk = ["\n### Entries blocked by the guard\n\n| EA | " + ' | '.join(m[2:] for m in MON) + ' | Total |\n|' + '---|' * (len(MON) + 2)]
for e, nm in NICE.items(): v = [T['W12'][2][(e, m)] for m in MON]; blk.append(f"| {nm} | " + ' | '.join(str(x) if x else '-' for x in v) + f' | **{sum(v)}** |')
(H / 'EA_MONTH.md').write_text('# Best 1-Step funded, last 12 months, EA x month (rewards every 14 days, $100k, 0.5%)\n' + '\n'.join(md + blk) + '\n')
print('\n'.join(md + blk))
