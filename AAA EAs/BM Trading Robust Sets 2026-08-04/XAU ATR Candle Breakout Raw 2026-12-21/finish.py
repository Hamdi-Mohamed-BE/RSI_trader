"""G11 full data: TRADES.csv (every trade in R), monthly R table, streaks / Sharpe / consistency, random-entry control, graph (cumulative R + drawdown). After analyze.py.
Run from AAA EAs/EA store: uv run --with numpy --with matplotlib python "<this>" """
import csv, importlib.util, json, math, sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt  # noqa: E702
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('an', H / 'analyze.py'); A = importlib.util.module_from_spec(s); s.loader.exec_module(A)
dt = lambda x: datetime.fromisoformat(x[:19])  # noqa: E731
have = [k for k in A.ST.V if (H / 'native' / f'nw-XAUUSD-{k}-all/trades.json.gz').exists()]; X = {}; out = {}
for k in have:
    ps, _ = A.positions(H / 'native' / f'nw-XAUUSD-{k}-all'); x = X[k] = A.rows(ps); day = defaultdict(float); mon = defaultdict(float); st = {'w': [], 'l': []}; cur = None; n = 0
    for r in x:
        day[r['c'][:10]] += r['r']; mon[r['c'][:7]] += r['r']; w = 'w' if r['r'] > 0 else 'l'
        if w == cur: n += 1
        else:
            if cur: st[cur].append(n)
            cur, n = w, 1
    st[cur].append(n); nd = 1818; mu = sum(day.values()) / nd; sd = math.sqrt(sum(v * v for v in day.values()) / nd - mu * mu)
    out[k] = dict(total_r=round(sum(r['r'] for r in x), 1), sharpe_annual_daily=round(mu / sd * math.sqrt(252), 2), profitable_months_pct=round(100 * sum(v > 0 for v in mon.values()) / 84, 1),
                  avg_win_streak=round(np.mean(st['w']), 2), avg_loss_streak=round(np.mean(st['l']), 2), max_loss_streak=max(st['l']), best_trade=round(max(r['r'] for r in x), 2),
                  worst_trade=round(min(r['r'] for r in x), 2), best_month=max(((round(v, 1), m) for m, v in mon.items())), worst_month=min(((round(v, 1), m) for m, v in mon.items())),
                  months={m: round(v, 1) for m, v in sorted(mon.items())}, long_r=round(sum(r['gross'] and r['r'] for r, p in zip(sorted(x, key=lambda r: r['c']), sorted(ps, key=lambda p: p['exits'][0][0])) if p['side'] > 0), 1))
    out[k]['short_r'] = round(out[k]['total_r'] - out[k]['long_r'], 1)
    if k.endswith('MAIN'):
        with open(H / 'TRADES.csv', 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f); w.writerow(['open_utc', 'close_utc', 'side', 'entry', 'stop', 'target', 'exit', 'exit_type', 'gross_R', 'cost_R', 'net_R', 'cumulative_R']); cum = 0.0
            for p in sorted(ps, key=lambda p: p['exits'][0][0]):
                u = abs(p['fill'] - p['sl']); g = p['side'] * (p['exits'][0][1] - p['fill']) / u; c = p['cost'] / (u * 100 * p['vol']); cum += g + c
                w.writerow([datetime.fromtimestamp(p['op'], A.UTC).strftime('%Y-%m-%d %H:%M:%S'), datetime.fromtimestamp(p['exits'][0][0], A.UTC).strftime('%Y-%m-%d %H:%M:%S'), 'buy' if p['side'] > 0 else 'sell',
                            p['fill'], p['sl'], p['tp'], p['exits'][0][1], p['why'], round(g, 3), round(c, 3), round(g + c, 3), round(cum, 2)])
        m = np.load(H.parent / 'Best 1-Step Since 2019 2026-12-15/bars/XAUUSD_m1.npy'); bars = [tuple([int(r[0])] + [float(v) for v in r[1:5]]) for r in m if r[0] >= A.C.START]
        q = [p for p in ps if p['exits'][0][0] < bars[-1][0]]; R1 = {id(p): p['side'] * (p['exits'][0][1] - p['fill']) / abs(p['fill'] - p['sl']) + p['cost'] / (abs(p['fill'] - p['sl']) * 100 * p['vol']) for p in q}
        tr = [dict(open_epoch=p['op'], side=p['side'], stop=abs(p['fill'] - p['sl']), target=abs(p['tp'] - p['fill']), hold_seconds=p['exits'][0][0] - p['op'], r=R1[id(p)]) for p in q]
        rc = A.rob.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=float(np.mean([r['cost_r'] for r in x]))); out[k]['random_entry'] = {a: b for a, b in rc.items() if a not in ('copies_totals', 'totals')}
fig, (a, b) = plt.subplots(2, 1, figsize=(11, 7), height_ratios=[3, 1], sharex=True); COL = {'MAIN': '#2a62c9', 'RANDDIR1': '#a3a3a3', 'RANDDIR2': '#6b6b6b'}; LAB = {'MAIN': 'ATR Candle Breakout', 'RANDDIR1': 'Random side 1', 'RANDDIR2': 'Random side 2'}
sp = A.ST.WINDOWS; a.axvspan(dt(sp['val'][0]), dt(sp['val'][1]), color='#f0efe9', zorder=0); b.axvspan(dt(sp['val'][0]), dt(sp['val'][1]), color='#f0efe9', zorder=0)
for k in reversed(have):
    t = k.split('_')[1]; xs = [datetime(2020, 1, 1)] + [dt(r['c']) for r in X[k]]; ys = np.r_[0, np.cumsum([r['r'] for r in X[k]])]; a.plot(xs, ys, color=COL[t], lw=2 if t == 'MAIN' else 1.2, label=f'{LAB[t]}: {ys[-1]:+.1f}R')
    if t == 'MAIN': dd = ys - np.maximum.accumulate(ys); b.fill_between(xs, dd, 0, color=COL[t], alpha=.25, lw=0); b.plot(xs, dd, color=COL[t], lw=1); b.annotate(f'worst {dd.min():.1f}R', (xs[int(dd.argmin())], dd.min()), xytext=(6, 2), textcoords='offset points', fontsize=9, color='#333')
for n, k in (('development', 'dev'), ('validation', 'val'), ('out of sample', 'oos')): a.text(dt(sp[k][0]), 1.01, ' ' + n, transform=a.get_xaxis_transform(), fontsize=8, color='#666')
for z in (a, b): z.axhline(0, color='#555', lw=.6); z.grid(alpha=.25); [z.spines[i].set_visible(False) for i in ('top', 'right')]
a.set_ylabel('Cumulative R, after costs'); b.set_ylabel('Drawdown (R)'); a.legend(loc='upper left', frameon=False); fig.suptitle('ATR Candle Breakout Gold (H1), raw test 2020 to 19 Dec 2026', fontsize=12, x=.01, ha='left'); fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=130)
(H / 'METRICS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8'); print(json.dumps(out, default=str)[:3500])
