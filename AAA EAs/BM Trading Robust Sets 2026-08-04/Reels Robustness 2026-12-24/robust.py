"""Stage-4/6 checks for the top reel survivors (owner 2026-12-24 'yes'): three-way MC, 2x spread cost, random-entry control (200 copies), best-day dependence.
Native ledgers from FX Time Of Day Reels Raw / Gold Reels Raw (unchanged). Units: no-stop rules 1R = 1% price move (net); London box 1R = the box (stop) distance.
Cost paid per trade = the bar spread at entry (Exness M1 bar spread, points x point). MC randomize extra cost = U[0, 2 x mean spread cost] per trade (declared here; the
default 0.05R assumes stop-based R and would be 5-10x the spread for the no-stop rules). Random-entry for no-stop rules: stop = 50% of price (never hit), R rescaled to that unit."""
import gzip, json, sys
from bisect import bisect_left
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; P = H.parent; sys.path.insert(0, str(P.parent / 'Calyx Research Pipeline'))
import robustness as rb  # noqa: E402
CASES = {'R5G GBPJPY Monday buy': ('FX Time Of Day Reels Raw 2026-12-24/native/nw-GBPJPY.exm1-R5G-all', 'GBPJPY', 'nostop'),
         'R5 EURJPY Monday buy': ('FX Time Of Day Reels Raw 2026-12-24/native/nw-EURJPY.exm1-R5-all', 'EURJPY', 'nostop'),
         'M9 gold first M5 candle buy': ('Gold Reels Raw 2026-12-24/native/nw-XAUUSD.exm1-M9-all', 'XAUUSD', 'nostop'),
         'M1 gold London first-hour box': ('Gold Reels Raw 2026-12-24/native/nw-XAUUSD.exm1-M1-all', 'XAUUSD', 'box')}
META = json.loads((H / 'bars/META.json').read_text())


def ep(s): return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())


def london_off(u):   # EU DST
    d = datetime.fromtimestamp(u, timezone.utc); y = d.year
    ls = lambda m: max(datetime(y, m, day, 1, tzinfo=timezone.utc) for day in range(25, 32) if datetime(y, m, day).weekday() == 6)  # noqa: E731
    return 3600 if ls(3).timestamp() <= u < ls(10).timestamp() else 0


def run(name, path, sym, kind):
    B = np.load(H / 'bars' / f'{sym}_m1.npy'); t = B[:, 0].astype(np.int64); pt = META[sym]['point']
    T = sorted(json.loads(gzip.open(P / path / 'trades.json.gz').read()), key=lambda x: x['open_time'])
    rows = []
    for x in T:
        o = ep(x['open_time']); c = ep(x['close_time']); s = 1 if x['side'] in ('Long', 'Buy') else -1; i = min(bisect_left(t, o - 59), len(t) - 1)
        spr = B[i, 6] * pt
        if kind == 'nostop':
            r = x['net_profit'] / (x['open_price'] * (100 if sym == 'XAUUSD' else 100000) * x['volume']) * 100 if sym == 'XAUUSD' else s * (x['close_price'] - x['open_price']) / x['open_price'] * 100
            cost = spr / x['open_price'] * 100; stop = 0.5 * x['open_price']; scale = 50.0   # r in stop units = r% / 50
            rows.append(dict(open_epoch=o, side=s, stop=stop, target=None, hold_seconds=c - o, r=r / scale, R=r, cost=cost, close_time=x['close_time'], net_profit=r))
        else:
            lo_ = o + london_off(o); lm = (lo_ % 86400) // 60; day0 = lo_ - lo_ % 86400
            a, b = ((8 * 60, 9 * 60) if lm < 14 * 60 + 30 else (13 * 60 + 30, 14 * 60 + 30))
            ua = day0 + a * 60 - london_off(o); ub = day0 + b * 60 - london_off(o)
            j0, j1 = bisect_left(t, ua), bisect_left(t, ub)
            if j1 <= j0: continue
            stop = float(B[j0:j1, 2].max() - B[j0:j1, 3].min())
            if stop <= 0: continue
            r = x['net_profit'] / 1000.0; cost = spr / stop
            rows.append(dict(open_epoch=o, side=s, stop=stop, target=None, hold_seconds=c - o, r=r, R=r, cost=cost, close_time=x['close_time'], net_profit=r))
    vals = [z['R'] for z in rows]; costs = [z['cost'] for z in rows]; mc_cost = float(np.mean(costs))
    yrs = (ep(T[-1]['open_time']) - ep(T[0]['open_time'])) / (365.25 * 86400); per_year = int(round(len(vals) / yrs))
    bars = [tuple(v) for v in B[:, :5].tolist()]
    re = rb.random_entry_control(rows, bars, copies=200, cost_r=float(np.mean([z['cost'] / (50.0 if kind == 'nostop' else 1.0) for z in rows])))
    out = dict(trades=len(vals), total_R=round(sum(vals), 2), mean_R=round(float(np.mean(vals)), 4), mean_spread_cost_R=round(mc_cost, 4),
               mc_full=rb.three_monte_carlo(vals, extra_cost=mc_cost), mc_1y=rb.three_monte_carlo(vals, extra_cost=mc_cost, horizon=per_year),
               cost=rb.cost_stress(vals, costs), random_entry=re, dependence=rb.dependence(rows, value='R'))
    return out


if __name__ == '__main__':
    res = {}
    for k, (p, s, kd) in CASES.items():
        res[k] = run(k, p, s, kd); r = res[k]
        print(k, '| n', r['trades'], 'R', r['total_R'], 'cost/trade', r['mean_spread_cost_R'], '| 2x', r['cost']['multiples']['2x'], r['cost']['verdict'], 'breakeven', r['cost']['breakeven_multiple'], flush=True)
        print('   MC full', {m: r['mc_full'][m].get('red_pct', r['mc_full'][m]) if isinstance(r['mc_full'][m], dict) else r['mc_full'][m] for m in r['mc_full']}, flush=True)
    (H / 'RESULTS.json').write_text(json.dumps(res, indent=1, default=str), encoding='utf-8')
