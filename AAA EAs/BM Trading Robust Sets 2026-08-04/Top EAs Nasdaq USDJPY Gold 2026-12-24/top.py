"""2026-12-24 owner: "from all the EAs we have show me the top 8 EAs with the highest returns, all Nasdaq and USDJPY and gold ones; USDJPY count in G7, G8 and the mixed version;
show me a full detailed graph". Profile-format lanes 2020-01-01 -> 2026-12-15 (Three Profiles POOL.json: 5-minute marks, weekend / holiday flat, costs in, 1R = initial stop),
USTEC / XAUUSD / USDJPY only, + Nasdaq 5M as installed now (EMA120 +0.5R DI ON lane, replaces the old-trail lane), + Nasdaq Noise Band, + USDJPY merged (G7 + G8 in one EA at half
risk per slot, as built; R = (G7 + G8) / 2). Ranked by total R (hindsight; in-sample). Run from AAA EAs/EA store: uv run --with numpy --with matplotlib python top.py"""
import importlib.util, json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import sys
AGGM = len(sys.argv) > 1 and sys.argv[1] == 'agg'   # 2026-12-24 owner: aggressive profile lanes (14 EAs incl. the 2 gold EAs)
ALL100 = len(sys.argv) > 1 and sys.argv[1] in ('all100', 'agg')   # 2026-12-24 owner: "show me all EAs that made 100R +" (every symbol, total R >= 100)
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('bd', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD)
POOL = json.loads((B / 'Three Profiles 2026-12-24/POOL.json').read_text(encoding='utf-8'))
NAMES = {'viewer-ndq-nx': 'Nasdaq Efficiency Breakout', 'usdjpy-breakout-nyc': 'USDJPY Breakout NYC (G7)', 'usdjpy-breakout-daily': 'USDJPY Breakout Daily (G8)',
         'usdjpy-merged': 'USDJPY Range Merged (G7+G8, half each)', 'nq-box-a1': 'NQ Box A1', 'nq-box-plain': 'NQ Box (raw)', 'nq-box-b2': 'NQ Box B2', 'nq-box-trend': 'NQ Box trend (raw)',
         'nasdaq-5m-ema120': 'Nasdaq 5M (EMA120, installed)', 'overnight-bias-orb': 'Overnight Bias ORB', 'noise-band-nq': 'Nasdaq Noise Band', 'twin-mom': 'Morning Momentum',
         'usdjpy-london-open-momentum': 'USDJPY London', 'usdjpy-gotobi': 'USDJPY Gotobi', 'atr-candle-breakout-xau': 'Gold ATR Candle', 'gold-breakout-ql-a': 'Gold Channel Breakout',
         'rel-strength': 'Relative Strength', 'larry-williams-breakout': 'Larry Williams', 'donchian-scalper-xau': 'Gold Donchian Scalper', 'us100-month-end-flow': 'US100 Month-End Flow',
         'orb-volume-profile': 'ORB Volume Profile', 'ema3': 'EMA3 (gold)', 'orb-volume-profile-volume-confirmed': 'ORB VP Volume Confirmed', 'fomc-gold': 'FOMC Gold',
         'xau-squeeze-momentum-standard': 'XAU Squeeze', 'xau-rsi-vwap': 'XAU RSI VWAP', 'us100-selective-orb-v3': 'US100 Selective ORB V3', 'turnaround-tuesday-us100-every-monday': 'TT US100 (every Monday)',
         'turnaround-tuesday-us100': 'TT US100', '3-way-gold#930930101': '3 Way Gold breakout', '3-way-gold#930930100': '3 Way Gold momentum', 'us100-orb-new-york-m30': 'US100 ORB NY M30',
         'dmc-fresh-reaction-us100': 'DMC Fresh US100'}
L = {}
for k, v in POOL['lanes'].items():
    syms = {c['symbol'] for c in v['candidates']}
    if (not ALL100 and not syms <= {'USTEC', 'XAUUSD', 'USDJPY'}) or k == 'nasdaq-5m-candle-momentum': continue
    L[k] = [(c, BD.R(c)) for c in v['candidates']]
ne = json.loads((B / 'Best 1-Step Nasdaq EMA120 2026-12-24/INPUTS-NE120.json').read_text(encoding='utf-8'))
L['nasdaq-5m-ema120'] = [(c, BD.R(c)) for c in ne['candidates'] if c['ea'] == 'nasdaq-5m-candle-momentum']
add = json.loads((B / 'Best 1-Step Add Noise Band QL 2026-12-24/INPUTS-ADD.json').read_text(encoding='utf-8'))
L['noise-band-nq'] = [(c, BD.R(c)) for c in add['candidates'] if c['ea'] == 'noise-band-ql2-nq']
L['usdjpy-merged'] = [(c, 0.5 * r) for c, r in L['usdjpy-breakout-nyc'] + L['usdjpy-breakout-daily']]
T0, T1 = POOL['year_begin_epoch'], POOL['year_end_exclusive_epoch']; MO = (T1 - T0) / 86400 / 30.4375; WD = MO * 21.74
ep = lambda d: datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()  # noqa: E731
SEG = {'dev 2020-23': (ep('2020-01-01'), ep('2023-12-15')), 'val 2024': (ep('2023-12-15'), ep('2024-12-15')), 'OOS 2025-26': (ep('2024-12-15'), ep('2026-12-15')), 'last 12 m': (ep('2025-12-15'), ep('2026-12-15'))}
out = {}
for k, v in L.items():
    v = sorted(v, key=lambda x: (x[0]['cl'] or x[0]['op'])); r = np.array([x[1] for x in v]); eq = np.cumsum(r); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max())
    yr = defaultdict(float); day = defaultdict(float)
    for c, x in v: yr[datetime.fromtimestamp(c['cl'] or c['op'], timezone.utc).year] += x; day[datetime.fromtimestamp(c['cl'] or c['op'], timezone.utc).date()] += x
    w, l = r[r > 0], r[r < 0]
    o = dict(name=NAMES.get(k, k), symbol='/'.join(sorted({c['symbol'] for c, _ in v})), trades=len(r), per_month=round(len(r) / MO, 1), per_day=round(len(r) / WD, 2), R=round(float(r.sum()), 1),
             PF=round(float(w.sum() / -l.sum()), 2), win=round(float((r > 0).mean() * 100), 1), avg_R=round(float(r.mean()), 3), dd=round(dd, 1), r_dd=round(float(r.sum()) / dd, 1),
             worst_day=round(min(day.values()), 2), best_day=round(max(day.values()), 2), years={y: round(x, 1) for y, x in sorted(yr.items())})
    for sname, (a, b) in SEG.items(): o[sname] = round(sum(x for c, x in v if a <= (c['cl'] or c['op']) < b), 1)
    o['curve'] = [((c['cl'] or c['op']), float(e)) for (c, _), e in zip(v, eq)]; out[k] = o
rank = sorted(out, key=lambda k: -out[k]['R'])
(H / ('RESULTS_AGG.json' if AGGM else 'RESULTS_ALL.json' if ALL100 else 'RESULTS.json')).write_text(json.dumps({k: {a: b for a, b in out[k].items() if a != 'curve'} for k in rank}, indent=1), encoding='utf-8')
print('| # | EA | Symbol | Trades (/month, /day) | R | PF | Win | Avg R | DD R | R/DD | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Last 12 m |')
print('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for i, k in enumerate(rank, 1):
    o = out[k]; y = o['years']
    print(f"| {i} | {o['name']} | {o['symbol']} | {o['trades']:,} ({o['per_month']}, {o['per_day']}) | +{o['R']} | {o['PF']} | {o['win']}% | {o['avg_R']:+.3f} | {o['dd']} | {o['r_dd']} | "
          + ' | '.join(f"{y.get(yy, 0):+.1f}" for yy in range(2020, 2027)) + f" | {o['last 12 m']:+.1f} |")
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import matplotlib.dates as mdates
AGGK = ['viewer-ndq-nx', 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily', 'nq-box-a1', 'nq-box-b2', 'nasdaq-5m-ema120', 'overnight-bias-orb', 'noise-band-nq', 'twin-mom', 'usdjpy-london-open-momentum', 'usdjpy-gotobi', 'gold-breakout-ql-a']   # PF >= 1.2 (owner 2026-12-24)
top = [k for k in rank if k in AGGK] if AGGM else [k for k in rank if out[k]['R'] >= 100] if ALL100 else rank[:8]
assert not AGGM or len(top) == 12, top
COL = ['#0072B2', '#E69F00', '#009E73', '#D55E00', '#CC79A7', '#56B4E9', '#7F6A00', '#444444', '#8C2D04', '#2E7D32', '#6A3D9A', '#B15928', '#1F78B4', '#E31A1C', '#33A02C', '#999933'][:len(top)]
fig = plt.figure(figsize=(16, 15) if ALL100 else (15, 13), dpi=120); gs = fig.add_gridspec(3, 1, height_ratios=[2.2, 1, 1.3], hspace=0.32)
a1 = fig.add_subplot(gs[0]); a2 = fig.add_subplot(gs[1], sharex=a1); a3 = fig.add_subplot(gs[2])
for i, (k, col) in enumerate(zip(top, COL)):
    o = out[k]; t = [datetime.fromtimestamp(x, timezone.utc) for x, _ in o['curve']]; e = np.array([y for _, y in o['curve']])
    a1.plot(t, e, color=col, lw=2, label=f"{i + 1}. {o['name']}  +{o['R']}R  PF {o['PF']}  DD {o['dd']}R  ({o['per_month']}/month)")
    a1.annotate(f"{i + 1}", (t[-1], e[-1]), xytext=(6, 0), textcoords='offset points', color=col, fontsize=10, fontweight='bold', va='center')
    a2.plot(t, e - np.maximum.accumulate(np.r_[0, e])[1:], color=col, lw=1.4)
a1.set_title(('Aggressive Top EAs profile: its 12 EAs (PF >= 1.2), ' if AGGM else 'Every EA with >= 100R (all symbols), ' if ALL100 else 'Top 8 Nasdaq / USDJPY / gold EAs by total R, ') + ' 2020-01-01 -> 2026-12-15 (each EA alone, 1R = its initial stop, costs in, weekend / holiday flat)', fontsize=11, loc='left')
a1.set_ylabel('Cumulative R'); a1.legend(loc='upper left', frameon=False, fontsize=9); a1.grid(alpha=0.25); a1.axhline(0, color='#999', lw=0.8)
a2.set_ylabel('Drawdown from peak (R)'); a2.grid(alpha=0.25); a2.set_title('Drawdown', fontsize=10, loc='left')
for ax in (a1, a2): ax.xaxis.set_major_locator(mdates.YearLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
yrs = list(range(2020, 2027)); wdt = 0.8 / len(top); x0 = np.arange(len(yrs))
for i, (k, col) in enumerate(zip(top, COL)):
    a3.bar(x0 - 0.4 + wdt * (i + 0.5), [out[k]['years'].get(y, 0) for y in yrs], wdt * 0.92, color=col, label=out[k]['name'])
a3.set_xticks(x0); a3.set_xticklabels([str(y) + (' (to 12-15)' if y == 2026 else '') for y in yrs]); a3.axhline(0, color='#999', lw=0.8); a3.grid(axis='y', alpha=0.25)
a3.set_ylabel('R per year'); a3.set_title('R per calendar year', fontsize=10, loc='left')
fig.savefig(H / ('AGG14.png' if AGGM else 'ALL100R.png' if ALL100 else 'TOP8.png'), bbox_inches='tight'); print('saved')
