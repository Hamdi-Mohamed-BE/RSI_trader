"""Stage 6 on the pick's native Model 4 ledger (PLAN.md). uv run --with numba python stage6.py"""
import gzip, json, os, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; RAWS = H.parent / 'Nasdaq IBS Riptide Raw 2026-12-03'
sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); sys.path.insert(0, str(H))
import buy_hold, robustness, calyx_pipeline  # noqa: E402
import engine as E  # noqa: E402
SYM = 'USTEC'; START, END = '2019-07-16', '2026-11-28'
W = dict(dev=(START, '2023-11-28'), val=('2023-11-28', '2024-11-28'), oos=('2024-11-28', END), all=(START, END))
YEARS = {str(y): (f'{y}-01-01' if y > 2019 else START, f'{y + 1}-01-01' if y < 2026 else END) for y in range(2019, 2027)}
STD = {'6m': '2026-05-28', '1y': '2025-11-28', '3y': '2023-11-28', '5y': '2021-11-28'}


def rows(name='PICK', w='all', base=H):
    T = sorted(json.loads(gzip.open(base / 'native' / f'nw-{SYM}-{name}-{w}' / 'trades.json.gz').read()), key=lambda t: t['close_time']); bal = 1e5; out = []
    for t in T:
        out.append(dict(open_time=t['open_time'], close_time=t['close_time'], r=t['net_profit'] / (0.01 * bal), cost_r=abs(t['total_costs']) / (0.01 * bal), net=t['net_profit'], swap=t['swap']))
        bal += t['net_profit']
    return out


def st(x_, a, b):
    x = [r for r in x_ if a <= r['open_time'][:10] < b]; mo = (E.ep(b) - E.ep(a)) / 86400 / 30.4375
    if not x: return dict(trades=0, total_r=0)
    R = [r['r'] for r in x]; gw = sum(v for v in R if v > 0); gl = -sum(v for v in R if v < 0); eq = pk = dd = 0.0
    for v in R: eq += v; pk = max(pk, eq); dd = max(dd, pk - eq)
    return dict(trades=len(x), per_month=round(len(x) / mo, 2), per_day=round(len(x) / mo / 21.74, 3), total_r=round(sum(R), 2), mean_r=round(sum(R) / len(R), 3),
                pf=round(gw / gl, 3) if gl else None, win=round(100 * sum(v > 0 for v in R) / len(R), 1), closed_dd_r=round(dd, 2), swap=round(sum(r['swap'] for r in x)),
                return_pct=round(sum(r['net'] for r in x) / 1e5 * 100, 1))


def main():
    P = rows(); F = json.loads((H / 'FINAL.json').read_text()); cfg = F['pick']['cfg']; out = dict(pick=cfg)
    out['windows'] = {k: st(P, *v) for k, v in W.items()}; out['years'] = {k: st(P, *v).get('total_r') for k, v in YEARS.items()}
    out['native_return_pct'] = round(sum(r['net'] for r in P) / 1e5 * 100, 1)
    out['equity_dd_relative_pct'] = buy_hold.relative_equity_dd(H / 'native/nw-USTEC-PICK-all/nw-USTEC-PICK-all.htm.gz')
    out['standard_windows'] = {w: dict(st(rows('PICK', w), a, END), native_return_pct=round(sum(r['net'] for r in rows('PICK', w)) / 1e5 * 100, 1),
                                       equity_dd_relative_pct=buy_hold.relative_equity_dd(H / f'native/nw-USTEC-PICK-{w}/nw-USTEC-PICK-{w}.htm.gz')) for w, a in STD.items()}
    D = E.Data(); tr = E.run(D, cfg); ed = {datetime.fromtimestamp(int(o), timezone.utc).strftime('%Y-%m-%d') for o in tr['op']}
    out['engine_parity'] = dict(native=len(P), engine=len(tr['r']), same_entry_day_pct=round(100 * sum(r['open_time'][:10] in ed for r in P) / len(P), 1),
                                native_r=round(sum(r['r'] for r in P), 1), engine_r=round(float(tr['r'].sum()), 1))
    R = [r['r'] for r in P]
    tw = robustness.three_monte_carlo(R, runs=1000, seed=20261104); tw1 = robustness.three_monte_carlo(R, runs=1000, seed=20261104, horizon=round(len(R) / 7.37))
    out['three_way_full'] = tw; out['three_way_one_year'] = tw1
    out['cost_stress'] = robustness.cost_stress(R, [r['cost_r'] for r in P])
    out['best_day'] = robustness.dependence(P, value='r', time='close_time')
    # random-entry control (PLAN): same decision time, random flat days, probability = pick entry rate, same exits; 200 copies
    flat = held = 0; e_set = {int(d) for d in tr['eday']}; inpos = False; ex_days = {}
    for o, c, d in zip(tr['op'], tr['cl'], tr['eday']): ex_days[int(d)] = int(c)
    k = E.DM.index(cfg['dmin']); last_exit = -1
    for d in range(len(D.days)):
        if D.idx[d, k] < 0: continue
        if inpos:
            if D.t[D.idx[d, k]] >= last_exit: inpos = False
            else: continue
        flat += 1
        if d in e_set: inpos = True; last_exit = ex_days[d]
        if inpos and D.t[D.idx[d, k]] >= last_exit: inpos = False
    p = len(tr['r']) / flat; ctrl = {}; rng = np.random.default_rng(20261111); copies = []
    for i in range(200): copies.append(E.run(D, cfg, rnd=rng.random(len(D.days)), rp=p))
    for w, (a, b) in W.items():
        real = E.stats(tr, a, b); cm = [E.stats(c, a, b) for c in copies]; mr = [c['mean_r'] for c in cm if c['trades']]
        ctrl[w] = dict(real_mean_r=real.get('mean_r'), real_trades=real['trades'], copies_mean_r=round(float(np.mean(mr)), 4), copies_median_trades=float(np.median([c['trades'] for c in cm])),
                       p_value=round(float(np.mean([v >= real['mean_r'] for v in mr])), 3))
    out['random_entry'] = dict(probability=round(p, 4), flat_decision_days=flat, windows=ctrl)
    days = defaultdict(float)
    for r in P: days[r['close_time'][:10]] += r['r']
    d0 = datetime.fromisoformat(START); allday = [(d0 + timedelta(days=i)).strftime('%Y-%m-%d') for i in range((datetime.fromisoformat(END) - d0).days) if (d0 + timedelta(days=i)).weekday() < 5]
    out['sharpe'] = dict(tested_configurations=F['configurations_tested'], **calyx_pipeline.sharpe_statistics([days.get(d, 0.0) for d in allday], F['configurations_tested'], 252))
    try: out['buy_hold'] = {k: {x: buy_hold.load(RAWS, SYM, k)[x] for x in ('return_pct', 'max_dd_pct')} for k in list(W) + list(STD)}
    except Exception as e: out['buy_hold'] = f'not available: {e}'
    out['walk_forward'] = {k: F['walk_forward'].get(k) for k in ('chained', 'blind', 'verdict')}
    out['gates'] = dict(validation=True, oos=json.loads((H / 'OOS.json').read_text())['oos_gate'], walk_forward=F['walk_forward']['verdict'], mc_resample=tw['resample']['red_pct'] <= 5,
                        mc_randomize=tw['randomize']['both']['red_pct'] <= 10, cost_2x=out['cost_stress']['multiples']['2x']['total'] > 0,
                        random_entry={w: v['p_value'] <= 0.10 for w, v in ctrl.items()}, best_day=out['best_day'].get('verdict'))
    (H / 'STAGE6.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for k in ('windows', 'years', 'native_return_pct', 'equity_dd_relative_pct', 'standard_windows', 'engine_parity', 'random_entry', 'sharpe', 'buy_hold', 'walk_forward', 'gates'):
        print(k, json.dumps(out[k], default=str)[:1400])
    print('MC full resample', tw['resample']['red_pct'], 'randomize', tw['randomize']['both']['red_pct'], 'reshuffle', {x: tw['reshuffle'].get(x) for x in ('clumped', 'real_dd_pct_rank', 'plan_dd')})
    print('MC 1y resample', tw1['resample']['red_pct'], 'randomize', tw1['randomize']['both']['red_pct'])
    print('cost', {m: v['total'] for m, v in out['cost_stress']['multiples'].items()}, 'best_day', {x: out['best_day'].get(x) for x in ('verdict', 'without_best_5_days', 'best_day_share')})


if __name__ == '__main__':
    main()
