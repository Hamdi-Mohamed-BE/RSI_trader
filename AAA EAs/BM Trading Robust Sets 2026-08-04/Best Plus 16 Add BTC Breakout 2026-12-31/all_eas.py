"""Owner 2026-12-31: "including this EA show me all profile EA graphs in one graph". Best Plus 16 as now built (BTC chart = long-only prior-day breakout) = streams
INPUTS-CMP_BP18_{OOS,IN}_SWAP_LONG (FTMO prices; 2020-21 part from the OOS stream: US100 before 2021-09-20 = Dukascopy, gold 2021 = Dukascopy), every EA at 1R, no guard. -> ALL_EAS.png / ALL_EAS.json"""
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; O = H.parent / 'Best Plus 16 Out Of Sample 2026-12-30'; UTC = timezone.utc
S0 = datetime(2020, 1, 1, tzinfo=UTC).timestamp(); CUT = json.loads((O / 'INPUTS-CMP_BP18_IN_SWAP_LONG.json').read_text())['year_begin_epoch']
C = [c for c in json.loads((O / 'INPUTS-CMP_BP18_OOS_SWAP_LONG.json').read_text())['candidates'] if S0 <= c['op'] < CUT] + json.loads((O / 'INPUTS-CMP_BP18_IN_SWAP_LONG.json').read_text())['candidates']
NAME = {'nasdaq-5m-candle-momentum': 'Nasdaq 5M', 'usdjpy-london-open-momentum': 'USDJPY London', 'ema3': 'EMA3 (gold)', 'overnight-bias-orb': 'Overnight Bias ORB',
        'gold-breakout-ql-a': 'Gold Channel Breakout', 'twin-mom': 'Morning Momentum', 'usdjpy-gotobi': 'USDJPY Gotobi', 'viewer-ndq-nx': 'Nasdaq Efficiency Breakout',
        'donchian-scalper-xau': 'Gold Donchian', 'gold-nightfollow-b': 'Gold NightFollow B', 'range-breakout-gold': 'Gold Range Breakout', 'nq-box-b2': 'NQ Box B2',
        'btc-pdhl-long': 'BTC Prior Day Breakout (NEW)', 'nq-box-a1': 'NQ Box A1', 'noise-band-nasdaq': 'Noise Band', 'rel-strength': 'Relative Strength',
        'usdjpy-breakout-nyc': 'USDJPY Breakout NYC', 'usdjpy-breakout-daily': 'USDJPY Breakout Daily'}
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
by = defaultdict(list)
for c in sorted(C, key=lambda c: c['cl']): by[c['ea']].append((c['cl'], R(c)))
assert set(by) == set(NAME), set(by) ^ set(NAME)
mo = (max(c['cl'] for c in C) - S0) / 86400 / 30.4375; out = {}
for ea, x in by.items():
    v = np.array([q[1] for q in x]); e = np.cumsum(v)
    out[NAME[ea]] = dict(trades=len(v), per_month=round(len(v) / mo, 1), R=round(float(v.sum()), 1), PF=round(float(v[v > 0].sum() / -v[v < 0].sum()), 2), win=round(100 * float((v > 0).mean()), 1),
                         dd=round(float((np.maximum.accumulate(np.r_[0, e])[1:] - e).max()), 1))
allv = sorted((c['cl'], R(c)) for c in C); va = np.array([q[1] for q in allv]); ea_ = np.cumsum(va); dda = ea_ - np.maximum.accumulate(np.r_[0, ea_])[1:]
out['PROFILE (18 EAs)'] = dict(trades=len(va), per_month=round(len(va) / mo, 1), R=round(float(va.sum()), 1), PF=round(float(va[va > 0].sum() / -va[va < 0].sum()), 2), win=round(100 * float((va > 0).mean()), 1), dd=round(float(-dda.min()), 1))
(H / 'ALL_EAS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
for k, v in sorted(out.items(), key=lambda kv: -kv[1]['R']): print(k, v)
import matplotlib; matplotlib.use('Agg'); matplotlib.rcParams['text.parse_math'] = False; import matplotlib.pyplot as plt, matplotlib.dates as md
fig, (ax, bx, cx) = plt.subplots(3, 1, figsize=(15, 13), dpi=130, gridspec_kw=dict(height_ratios=[3.2, 2, 1]))
cols = plt.get_cmap('tab20').colors; order = sorted(by, key=lambda k: -out[NAME[k]]['R'])
for i, ea in enumerate(order):
    x = by[ea]; t = [datetime.fromtimestamp(q[0], UTC) for q in x]; e = np.cumsum([q[1] for q in x]); s = out[NAME[ea]]; new = ea == 'btc-pdhl-long'
    ax.plot(t, e, color='#000000' if new else cols[i % 20], lw=2.6 if new else 1.2, zorder=5 if new else 2,
            label=f"{NAME[ea]}: {s['R']:+.0f}R, PF {s['PF']}, {s['trades']} tr ({s['per_month']}/mo), DD {s['dd']}R")
ax.axhline(0, color='#888', lw=0.6); ax.set_ylabel('Cumulative R per EA (1R each)'); ax.legend(loc='upper left', fontsize=7.6, frameon=False, ncol=2)
ax.set_title('Best Plus 16 as built 2026-12-31 (BTC chart = long-only prior-day breakout, black), every EA on FTMO prices 2020 -> 2026-12-15, no guard, 1R each', fontsize=11)
p = out['PROFILE (18 EAs)']; t = [datetime.fromtimestamp(q[0], UTC) for q in allv]
bx.plot(t, ea_, color='#2a6fdb', lw=1.8); bx.set_ylabel('Profile cumulative R'); bx.axhline(0, color='#888', lw=0.6)
bx.set_title(f"Whole profile (all 18 together): {p['R']:+.0f}R, PF {p['PF']}, win {p['win']}%, {p['trades']} trades ({p['per_month']}/month), max DD {p['dd']}R  "
             f"|  $25k at 0.25% = +${p['R'] * 62.5:,.0f}, max DD ${p['dd'] * 62.5:,.0f} (no guard, no payouts)", fontsize=10)
cx.fill_between(t, dda, 0, color='#c0392b', alpha=0.35, lw=0); cx.plot(t, dda, color='#c0392b', lw=0.7); cx.set_ylabel('Profile DD (R)')
for a in (ax, bx, cx):
    a.xaxis.set_major_locator(md.YearLocator()); a.xaxis.set_major_formatter(md.DateFormatter('%Y'))
    for s_ in ('top', 'right'): a.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(H / 'ALL_EAS.png'); print('saved')
