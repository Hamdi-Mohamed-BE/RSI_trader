"""2025-2026 in detail (owner 2026-12-29): monthly R, per-EA R per year, FTMO 1-Step $100k path events (guard / no guard, from 2025-01-01 and 2026-01-01), old vs new, all 3 profiles.
Streams = INPUTS-{P}_{OLD,NEW}.json (0.5% per trade, 1R = initial stop, weekend flat, closed trades by close time). -> DETAILS.md, DETAILS.json, DETAILS_MONTHLY.png, DETAILS_EA.png"""
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).parent; S = json.loads((H / 'SIMS.json').read_text()); UTC = timezone.utc
NAME = {'P16': 'Best Plus 16', 'CUR': 'Current 12', 'STD': 'Steady 12'}
LAB = {'nasdaq-5m-candle-momentum': 'Nasdaq 5M Momentum', 'usdjpy-london-open-momentum': 'USDJPY London Open', 'ema3': 'Gold EMA3 Trend', 'us100-selective-orb-v3': 'US100 Selective ORB V3',
       'xau-rsi-vwap': 'XAU RSI VWAP', 'orb-volume-profile-volume-confirmed': 'Gold ORB VP Volume Confirmed', 'overnight-bias-orb': 'Overnight Bias ORB', 'gold-breakout-ql': 'Gold Channel Breakout',
       'morning-momentum': 'Morning Momentum', 'usdjpy-gotobi': 'USDJPY Gotobi', 'nasdaq-efficiency-breakout': 'Nasdaq Efficiency Breakout', 'donchian-scalper': 'Gold Donchian Scalper',
       'range-breakout-gold': 'Gold Range Breakout', 'gold-nightfollow-b': 'Gold NightFollow B (new)', 'nq-box-b2': 'NQ Box B2', 'btc-gold-breakout': 'BTC Channel Breakout',
       'usdjpy-breakout-nyc': 'USDJPY Breakout NYC', 'usdjpy-breakout-daily': 'USDJPY Breakout Daily', 'btc-gold-breakout-ql': 'BTC Channel Breakout', 'donchian-scalper-xau': 'Gold Donchian Scalper',
       'gold-breakout-ql-a': 'Gold Channel Breakout', 'twin-mom': 'Morning Momentum', 'viewer-ndq-nx': 'Nasdaq Efficiency Breakout'}
MONTHS = [f'{y}-{m:02d}' for y in (2025, 2026) for m in range(1, 13)]
def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']
def load(p, v):
    t0 = datetime(2025, 1, 1, tzinfo=UTC).timestamp()
    return [c for c in json.loads((H / f'INPUTS-{p}_{v}.json').read_text())['candidates'] if c['cl'] and c['cl'] >= t0]
OUT = {}; md = ['# 2025-2026 in detail: old vs new (XAU RSI VWAP + US100 Selective ORB V3 out, Gold NightFollow B in)', '',
               '0.5% risk per trade, 1R = the initial stop, closed trades by close date, weekend / holiday flat. Best Plus 16 = Exness-price stream; Current / Steady = FTMO prices. Data end 2026-12-15 (Dec 2026 partial).', '']
for p in NAME:
    o = {}
    for v in ('OLD', 'NEW'):
        cs = load(p, v); mon = defaultdict(float); mn = defaultdict(int); ea = defaultdict(lambda: defaultdict(float)); en = defaultdict(lambda: defaultdict(int))
        for c in cs:
            d = datetime.fromtimestamp(c['cl'], UTC); k = d.strftime('%Y-%m'); r = R(c); mon[k] += r; mn[k] += 1; ea[c['ea']][d.year] += r; en[c['ea']][d.year] += 1
        r = np.array([R(c) for c in sorted(cs, key=lambda c: c['cl'])]); e = np.cumsum(r)
        o[v] = dict(monthly={k: [round(mon[k], 1), mn[k]] for k in MONTHS}, ea={k: {y: [round(ea[k][y], 1), en[k][y]] for y in (2025, 2026)} for k in ea},
                    total=round(float(r.sum()), 1), trades=len(cs), dd=round(float(np.max(np.maximum.accumulate(np.r_[0, e]) - np.r_[0, e])), 1),
                    green=sum(mon[k] > 0 for k in MONTHS if mn[k]), months=sum(1 for k in MONTHS if mn[k]), worst=min((mon[k], k) for k in MONTHS if mn[k]), best=max((mon[k], k) for k in MONTHS if mn[k]))
    OUT[p] = o; N, Ol = o['NEW'], o['OLD']
    md += [f'## {NAME[p]}', '', f"Old: {Ol['trades']} trades, {Ol['total']:+}R, DD {Ol['dd']}R, green months {Ol['green']}/{Ol['months']}. New: {N['trades']} trades ({N['trades']/23.5:.0f}/month, {N['trades']/510:.1f}/day), "
           f"{N['total']:+}R, DD {N['dd']}R, green months {N['green']}/{N['months']}, best {N['best'][1]} {N['best'][0]:+.1f}R, worst {N['worst'][1]} {N['worst'][0]:+.1f}R.", '',
           '| Month | Old R | New R | New trades |', '|---|---|---|---|']
    md += [f"| {k} | {Ol['monthly'][k][0]:+.1f} | {N['monthly'][k][0]:+.1f} | {N['monthly'][k][1]} |" for k in MONTHS]
    for y in (2025, 2026):
        md.append(f"| **{y}** | **{sum(Ol['monthly'][k][0] for k in MONTHS if k.startswith(str(y))):+.1f}** | **{sum(N['monthly'][k][0] for k in MONTHS if k.startswith(str(y))):+.1f}** | **{sum(N['monthly'][k][1] for k in MONTHS if k.startswith(str(y)))}** |")
    md += ['', '| EA | 2025 R (trades) | 2026 R (trades) | 2025-26 R |', '|---|---|---|---|']
    keys = sorted(set(N['ea']) | set(Ol['ea']), key=lambda k: -sum(v[0] for v in (N['ea'].get(k) or Ol['ea'][k]).values()))
    for k in keys:
        x = N['ea'].get(k); gone = x is None; x = x or Ol['ea'][k]
        md.append(f"| {LAB.get(k, k)}{' (removed)' if gone else ''} | {x[2025][0]:+.1f} ({x[2025][1]}) | {x[2026][0]:+.1f} ({x[2026][1]}) | {x[2025][0] + x[2026][0]:+.1f} |")
    md += ['', 'FTMO 1-Step $100k, 0.5%, fee $463, payout every 30 d at 90%, new challenge after a loss:', '']
    for v in ('OLD', 'NEW'):
        for g in ('guard', 'no guard'):
            for st in ('from2025', 'from2026'):
                x = S[f'{p}_{v} {g}']['paths'][st]
                md += [f"**{'as built' if v == 'OLD' else 'new'}, {g}, {st[4:]} start:** {x['challenges']} challenge(s), {x['failed']} failed, {x['funded_lost']} funded lost, {x['payouts']} payouts ${x['paid']:,}, net ${x['net']:,}", '']
                md += ['    ' + e for e in x['events']] + ['']
(H / 'DETAILS.md').write_text('\n'.join(md), encoding='utf-8'); (H / 'DETAILS.json').write_text(json.dumps(OUT, indent=1, default=str))
# monthly graph
fig, ax = plt.subplots(3, 1, figsize=(17, 12), sharex=True); x = np.arange(24)
for a, p in zip(ax, NAME):
    for k, (v, col) in enumerate((('OLD', '#9aa6b2'), ('NEW', '#c9a227'))):
        vals = [OUT[p][v]['monthly'][m][0] for m in MONTHS]; a.bar(x + (k - 0.5) * 0.4, vals, 0.4, color=col, label=('as built' if v == 'OLD' else 'new') + f": {OUT[p][v]['total']:+.0f}R, green months {OUT[p][v]['green']}/{OUT[p][v]['months']}")
    for xi, m in zip(x, MONTHS): v = OUT[p]['NEW']['monthly'][m][0]; a.text(xi + 0.2, v + (1 if v >= 0 else -4), f'{v:+.0f}', ha='center', fontsize=6.5)
    a.axhline(0, color='black', lw=0.7); a.set_title(f'{NAME[p]}: R per month 2025-2026 (0.5% per trade, closed trades; Dec 2026 to the 15th)', fontsize=10); a.legend(fontsize=8, loc='upper left'); a.grid(alpha=0.25, axis='y')
ax[-1].set_xticks(x); ax[-1].set_xticklabels(MONTHS, rotation=60, fontsize=8); fig.tight_layout(); fig.savefig(H / 'DETAILS_MONTHLY.png', dpi=100)
# per-EA graph
fig, ax = plt.subplots(1, 3, figsize=(20, 7.5))
for a, p in zip(ax, NAME):
    N, Ol = OUT[p]['NEW'], OUT[p]['OLD']; keys = sorted(set(N['ea']) | set(Ol['ea']), key=lambda k: sum(v[0] for v in (N['ea'].get(k) or Ol['ea'][k]).values())); y = np.arange(len(keys))
    for k, (yr, col) in enumerate(((2025, '#6b8fb5'), (2026, '#c9a227'))):
        vals = [(N['ea'].get(e) or Ol['ea'][e])[yr][0] for e in keys]
        a.barh(y + (k - 0.5) * 0.4, vals, 0.4, color=col, label=str(yr), hatch=['//' if e not in N['ea'] else '' for e in keys], edgecolor=['black' if e not in N['ea'] else col for e in keys])
    a.set_yticks(y); a.set_yticklabels([LAB.get(e, e) + (' (removed)' if e not in N['ea'] else '') for e in keys], fontsize=8); a.axvline(0, color='black', lw=0.7)
    a.set_title(f"{NAME[p]}: R per EA, 2025 vs 2026\nnew total {N['total']:+.0f}R vs old {Ol['total']:+.0f}R (hatched = removed)", fontsize=9.5); a.legend(fontsize=8, loc='lower right'); a.grid(alpha=0.25, axis='x')
fig.tight_layout(); fig.savefig(H / 'DETAILS_EA.png', dpi=100); print('ok')
