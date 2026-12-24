"""Stage-4/6 checks for the surviving NQ_MAIN (S&P / DAX failed the raw gate; dropped). Owner rule: raw gate = R > 0 and PF >= 1.15 with dev / val / OOS positive.
export : read-only USTEC M1 bars 2020-01-01 -> 2026-12-20 (with spread) from the RUNNING normal MT5 (no orders, no settings) -> bars/USTEC_m1.npy
check  : three-way MC, cost stress (cost = commission + negative swap + spread at the entry bar), random-entry control (200 copies), best-day dependence.
Run from AAA EAs/EA store: uv run --with numpy [--with MetaTrader5] python robust.py export | check"""
import importlib.util, json, statistics, sys
from bisect import bisect_left
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline'))


def export():
    import MetaTrader5 as mt5
    assert mt5.initialize(), mt5.last_error()
    r = mt5.copy_rates_range('USTEC', mt5.TIMEFRAME_M1, datetime(2020, 1, 1, tzinfo=timezone.utc), datetime(2026, 12, 20, tzinfo=timezone.utc)); pt = mt5.symbol_info('USTEC').point; mt5.shutdown()
    m = np.column_stack([r['time'].astype(np.float64), r['open'], r['high'], r['low'], r['close'], r['spread'].astype(np.float64) * pt]); np.save(H / 'bars' / 'USTEC_m1.npy', m); print(m.shape, 'point', pt)


def check(key='NQ_MAIN', sym='USTEC.exm1', target_r=2.0):
    import robustness as rb
    s = importlib.util.spec_from_file_location('st', H / 'study.py'); ST = importlib.util.module_from_spec(s); s.loader.exec_module(ST)
    s2 = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s2); s2.loader.exec_module(BD); BD.H = H
    M = np.load(H / 'bars' / 'USTEC_m1.npy'); t = M[:, 0].astype(np.int64)
    P = BD.positions(key); v = [BD.ppl(p) for p in P]; med = statistics.median([x for x in v if x and x > 0]); rows = []
    for p, x in zip(P, v):
        if p['sl'] <= 0: continue
        x = x if x and x > 0 and abs(x / med - 1) < 0.5 else med; cl = max(e[0] for e in p['exits']); risk = abs(p['fill'] - p['sl']) * x * p['vol']
        com = ST.COM[sym] * p['vol']; net = p['gross'] + p['com'] + p['swap'] - com
        i = min(max(bisect_left(t, p['op'] - 59), 0), len(t) - 1); spr = M[i, 5] * x * p['vol']
        cost = com + max(-p['swap'], 0) + spr
        rows.append(dict(open_epoch=p['op'], side=p['side'], stop=abs(p['fill'] - p['sl']), target=target_r * abs(p['fill'] - p['sl']), hold_seconds=cl - p['op'], r=net / risk,
                         cost=cost / risk, close_time=datetime.fromtimestamp(cl, timezone.utc).isoformat(), estimated_r=net / risk))
    R = [q['r'] for q in rows]; C = [q['cost'] for q in rows]
    bars = [(int(a), float(o), float(h), float(l), float(c)) for a, o, h, l, c in M[:, :5]]
    out = dict(trades=len(R), R=round(sum(R), 2), mean_cost_r=round(float(np.mean(C)), 4),
               mc=rb.three_monte_carlo(R), mc_1y=rb.three_monte_carlo(R, horizon=round(len(R) / 7)), cost=rb.cost_stress(R, C),
               random_entry=rb.random_entry_control(rows, bars, cost_r=float(np.mean(C))), dependence=rb.dependence(rows, value='estimated_r'))
    (H / 'ROBUST.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    mc = out['mc']; print('trades', out['trades'], 'R', out['R'], 'mean cost R', out['mean_cost_r'])
    print('MC full: resample red', mc['resample']['red_pct'], '% randomize red', mc['randomize']['both']['red_pct'], '% real DD worse than', mc['reshuffle']['real_drawdown_worse_than_pct'], '% of shuffles')
    print('MC 1y: resample red', out['mc_1y']['resample']['red_pct'], '% randomize red', out['mc_1y']['randomize']['both']['red_pct'], '%')
    print('cost', {k: v['total'] for k, v in out['cost']['multiples'].items()}, 'breakeven x', out['cost']['breakeven_multiple'], out['cost']['verdict'])
    re = out['random_entry']; print('random entry real', re['real_mean_r'], 'random p50', re['random_mean_r']['p50'], 'p95', re['random_mean_r']['p95'], 'p', re['p_value'], re['verdict'])
    print('dependence', {k: out['dependence'][k] for k in list(out['dependence'])[:8]})


if __name__ == '__main__':
    export() if sys.argv[1] == 'export' else check()
