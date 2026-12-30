"""Optimisation graphs: per EA cumulative R of the installed version (native, profile weekend flat) vs the best development finalist, dev / validation / OOS shaded. -> OPTIMIZATION.png"""
import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
matplotlib.rcParams['text.parse_math'] = False
H = Path(__file__).resolve().parent; UTC = timezone.utc
import sys
KEYS = ['nasdaq-efficiency-breakout', 'usdjpy-gotobi', 'donchian-scalper', 'xau-rsi-vwap', 'us100-selective-orb-v3', 'orb-volume-profile-volume-confirmed']
B16 = len(sys.argv) > 1 and sys.argv[1] == 'b16'
if B16: KEYS = ['ema3', 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily']
NAME = {'nasdaq-efficiency-breakout': 'Nasdaq Efficiency Breakout', 'usdjpy-gotobi': 'USDJPY Gotobi', 'donchian-scalper': 'Gold Donchian Scalper', 'xau-rsi-vwap': 'XAU RSI VWAP',
        'us100-selective-orb-v3': 'US100 Selective ORB V3', 'orb-volume-profile-volume-confirmed': 'ORB VP Volume Confirmed (gold)', 'ema3': 'EMA3 (gold H4)', 'usdjpy-breakout-nyc': 'USDJPY Breakout NYC', 'usdjpy-breakout-daily': 'USDJPY Breakout Daily'}
G = json.loads((H / 'GATES.json').read_text()); TV, TO = datetime(2023, 12, 19, tzinfo=UTC), datetime(2024, 12, 19, tzinfo=UTC)
fig, axs = plt.subplots(1, 3, figsize=(22, 6.6)) if B16 else plt.subplots(2, 3, figsize=(22, 11.5))
for ax, k in zip(axs.ravel(), KEYS):
    r = json.loads((H / 'search' / f'{k}.json').read_text()); z = np.load(H / 'search' / f'{k}.npz'); op = z['op']; d = [datetime.fromtimestamp(int(t), UTC) for t in op]
    raw = z['raw']; ax.axvspan(TV, TO, color='#f2e6c9', alpha=.6); ax.axvspan(TO, datetime(2026, 12, 19, tzinfo=UTC), color='#e3ecf6', alpha=.6)
    def line(R, col, lab, lw=2):
        m = ~np.isnan(R); ax.plot(np.array(d)[m], np.cumsum(R[m]), color=col, lw=lw, label=lab)
    a = r['raw']; tot = sum(a[p]['R'] for p in a); n = sum(a[p]['trades'] for p in a); w = sum(a[p]['win'] * a[p]['trades'] for p in a) / n
    line(raw, '#1f5fa8', f"INSTALLED: {n} trades ({n / 83.6:.1f}/mo), {tot:+.1f}R, win {w:.1f}% | val {a['val']['R']:+.1f}R, R/DD {a['val']['RDD']}")
    if len(z['finR']):
        fi = [list(map(int, x)) for x in z['fin']].index(r['pick']['cfg']) if r['pick'] else 0; f = r['finalists'][fi]; R = z['finR'][fi]; al = f['all']
        line(R, '#d9822b', f"{'VALIDATION PICK' if r['pick'] else 'BEST DEV'}: {al['trades']} trades, {al['R']:+.1f}R, win {al['win']}% | val {f['val']['R']:+.1f}R, R/DD {f['val']['RDD']}", 1.6)
        ax.text(0.01, 0.80, 'best dev = ' + ('' if r['passA_pick'] == 'all' else r['passA_pick'] + ' + ') + f['label'], transform=ax.transAxes, fontsize=7.3, color='#8a4f12', wrap=True)
    wf = G[k]['walk_forward']['verdict']; v = 'KEEP INSTALLED'
    vv = 'beat installed in 2024' if r['pick'] else 'not better in 2024'
    ax.set_title(f"{NAME[k]}\n{r['configs']:,} exit settings x {len(r['passA'])} filters: {vv}, walk-forward {wf}  ->  {v}", fontsize=10)
    ax.legend(fontsize=7.6, frameon=False, loc='upper left'); ax.grid(alpha=.25); ax.set_ylabel('cumulative R')
fig.suptitle(('Best Plus 16: full optimisation of its 3 never-optimised EAs' if B16 else 'Steady: full optimisation of the 6 never-optimised EAs') + ' (FTMO prices 2020 -> 19 Dec 2026; beige = validation 2024, blue = 2025-26 shown after the decision)', fontsize=12.5)
fig.tight_layout(rect=(0, 0, 1, .93 if B16 else .96)); fig.savefig(H / ('OPTIMIZATION_B16.png' if B16 else 'OPTIMIZATION.png'), dpi=92)
