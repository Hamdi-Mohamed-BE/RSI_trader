"""XAU News Rebuild Raw 2026-12-09 - BALANCE.png (cumulative net R per style, small multiples) + tables for REPORT.md. python report.py"""
import json
from datetime import datetime, timezone
from pathlib import Path
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
H = Path(__file__).resolve().parent
R = json.loads((H / 'RESULTS.json').read_text(encoding='utf-8'))
NAMES = dict(S1='S1 Straddle (pre-release stop orders)', S2='S2 Breakout (first release candle)', S3='S3 Pullback (after first 5 min)', S4='S4 FOMC press conference')
INK, MUTED, GRID = '#1f2328', '#6e7781', '#d8dee4'
COL = dict(S1='#c2410c', S2='#b45309', S3='#7c3aed', S4='#1d4ed8')

fig, axs = plt.subplots(2, 2, figsize=(12, 7), dpi=130)
for ax, st in zip(axs.flat, ('S1', 'S2', 'S3', 'S4')):
    tr = sorted(json.loads((H / f'ledgers/{st}.json').read_text()), key=lambda d: d['close_ms'])
    x, y, c = [], [], 0.0
    for d in tr: c += d['r']; x.append(datetime.fromtimestamp(d['close_ms'] / 1000, timezone.utc)); y.append(c)
    ax.step(x, y, where='post', color=COL[st], lw=2)
    ax.axhline(0, color=MUTED, lw=1)
    for a in ('2023-12-05', '2024-12-05'): ax.axvline(datetime.fromisoformat(a), color=GRID, lw=1, ls='--')
    s = R[st]['all']
    ax.set_title(f"{NAMES[st]}\n{s['trades']} trades, {s['per_month']}/month, PF {s['pf']}, {s['net_r']:+.1f}R", fontsize=10, color=INK, loc='left')
    ax.set_ylabel('cumulative net R', color=MUTED, fontsize=9); ax.grid(axis='y', color=GRID, lw=0.6)
    ax.xaxis.set_major_locator(mdates.YearLocator(2)); ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
    ax.tick_params(colors=MUTED, labelsize=8)
fig.suptitle('XAUUSD news rebuild - Dukascopy real ticks, 2016-01 -> 2026-12 (dashed: validation and OOS start)', fontsize=11, color=INK, x=0.01, ha='left')
fig.tight_layout(); fig.savefig(H / 'BALANCE.png'); print('BALANCE.png')

rows = ['| Style | Trades | /month | /day | Win % | PF | Net R | Avg R | Max DD R | Dev R | Val R | OOS R | Last 12 m R | $10k at 0.5% | Gate |', '|' + '---|' * 15]
for st in ('S1', 'S2', 'S3', 'S4'):
    s = R[st]; a = s['all']; sp = s['split']
    rows.append(f"| {NAMES[st]} | {a['trades']} | {a['per_month']} | {a['per_day']} | {a['win_pct']} | {a['pf']} | {a['net_r']:+.1f} | {a['avg_r']:+.3f} | {a['max_dd_r']} | "
                f"{sp['dev']['net_r']:+.1f} | {sp['val']['net_r']:+.1f} | {sp['oos']['net_r']:+.1f} | {s['last12']['net_r']:+.1f} | {s['money']['return_pct']:+.1f}% | {s['gate']['verdict']} |")
print('\n'.join(rows))
print()
for k, s in R['sensitivity'].items():
    a = s['all']; print(f"| {k} | {a['trades']} | {a['per_month']} | {a['win_pct']} | {a['pf']} | {a['net_r']:+.1f} | {a['avg_r']:+.3f} | {s['split']['dev']['net_r']:+.1f} | {s['split']['val']['net_r']:+.1f} | {s['split']['oos']['net_r']:+.1f} |")
