"""2026-12-25 owner: full detailed table per EA on BTCUSD (Efficiency Breakout, Gold Breakout QL, Donchian). python detail.py <ea key> ... -> DETAIL-<key>.json"""
import json, statistics, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
src = (H / 'analyze.py').read_text(encoding='utf-8'); src = src[:src.index('out = {}')]
g = {'__file__': str(H / 'analyze.py')}; exec(compile(src, 'analyze', 'exec'), g); BD = g['BD']
dt = lambda t: datetime.fromtimestamp(t, timezone.utc)  # noqa: E731


def block(P):
    if not P: return dict(trades=0)
    v = np.array([p['R'] for p in P]); eq = np.cumsum(v); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max())
    w, l = v[v > 0], v[v <= 0]; streak = best = 0
    for x in v: streak = streak + 1 if x <= 0 else 0; best = max(best, streak)
    usd = sum(p['net'] for p in P)
    return dict(trades=len(P), R=round(float(v.sum()), 1), usd=round(usd), PF=round(float(w.sum() / -l.sum()), 2) if len(l) and l.sum() < 0 else None, win=round(100 * len(w) / len(v), 1),
                avg_win_R=round(float(w.mean()), 2) if len(w) else None, avg_loss_R=round(float(l.mean()), 2) if len(l) else None, exp_R=round(float(v.mean()), 3),
                best_R=round(float(v.max()), 2), worst_R=round(float(v.min()), 2), dd_R=round(dd, 1), max_losing_streak=best,
                hold_h_median=round(statistics.median(p['hold'] for p in P), 1), swap_usd=round(sum(p['swap'] for p in P)), com_usd=round(sum(p['com'] for p in P)))


for key in sys.argv[1:]:
    Pp = BD.positions(f'BTCUSD-{key}'); vals = [BD.ppl(x) for x in Pp]; med = statistics.median([x for x in vals if x and x > 0]); P = []
    for p, x in zip(Pp, vals):
        if p['sl'] <= 0: continue
        x = x if x and x > 0 and abs(x / med - 1) < 0.5 else med; cl = max(e[0] for e in p['exits']); net = p['gross'] + p['com'] + p['swap']
        P.append(dict(op=p['op'], side=p['side'], R=net / (abs(p['fill'] - p['sl']) * x * p['vol']), net=net, swap=p['swap'], com=p['com'], hold=(cl - p['op']) / 3600, stop_pct=100 * abs(p['fill'] - p['sl']) / p['fill'], tp=p['tp'] > 0))
    out = dict(all=block(P), longs=block([p for p in P if p['side'] > 0]), shorts=block([p for p in P if p['side'] < 0]),
               years={str(y): block([p for p in P if dt(p['op']).year == y]) for y in range(2020, 2027)},
               windows={w: block([p for p in P if g['ep'](a) <= p['op'] < g['ep'](b)]) for w, (a, b) in g['W'].items()},
               months_2026={f'2026-{m:02d}': block([p for p in P if dt(p['op']).year == 2026 and dt(p['op']).month == m]) for m in range(1, 13)},
               entry_hour_utc={str(h): block([p for p in P if dt(p['op']).hour == h]).get('R') for h in range(24)},
               weekday_R=[block([p for p in P if dt(p['op']).weekday() == d]).get('R') for d in range(7)],
               stop_pct_median=round(statistics.median(p['stop_pct'] for p in P), 3), months=round((g['ep']('2026-12-24') - g['ep']('2020-01-01')) / 86400 / 30.4375, 1))
    run = json.loads((H / 'native' / f'BTCUSD-{key}' / 'run.json').read_text(encoding='utf-8'))['metrics']; out['mt5'] = run
    (H / f'DETAIL-{key}.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(key, json.dumps({k: out[k] for k in ('all', 'longs', 'shorts', 'stop_pct_median', 'mt5')}))
    for y, b in out['years'].items(): print(' ', y, b)
    for w, b in out['windows'].items(): print(' ', w, b)
    print('  hours', out['entry_hour_utc']); print('  weekday', out['weekday_R'])
