"""Stage 6 on the frozen pick's native Model 4 ledger (PLAN.md). Run from AAA EAs/EA store: uv run --with numba --with pandas python "<this>" buyhold | report"""
import gzip, json, os, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); sys.path.insert(0, str(H))
import buy_hold, robustness, calyx_pipeline  # noqa: E402
import engine as E  # noqa: E402

SYM = 'XAUUSD'; START, END = '2019-01-01', '2026-11-28'
W = dict(dev=('2019-01-01', '2023-11-28'), val=('2023-11-28', '2024-11-28'), oos=('2024-11-28', '2026-11-28'), all=(START, END))
YEARS = {str(y): (f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else END) for y in range(2019, 2027)}


def native_rows(name='PICK', w='all'):
    T = sorted(json.loads(gzip.open(H / 'native' / f'nw-{SYM}-{name}-{w}' / 'trades.json.gz').read()), key=lambda t: t['close_time']); bal = 1e5; out = []
    for t in T:
        risk = 0.01 * bal
        out.append(dict(open_time=t['open_time'], close_time=t['close_time'], side=1 if t['side'] == 'Long' else -1, r=t['net_profit'] / risk, cost_r=abs(t['total_costs']) / risk,
                        net=t['net_profit'], open_price=t['open_price'], close_price=t['close_price'], why=(t.get('exit_comment') or '')[:2])); bal += t['net_profit']
    return out


def st(rows, a, b):
    x = [r for r in rows if a <= r['open_time'][:10] < b]; mo = (E.ep(b) - E.ep(a)) / 86400 / 30.4375
    if not x: return dict(trades=0)
    R = [r['r'] for r in x]; gw = sum(v for v in R if v > 0); gl = -sum(v for v in R if v < 0); eq = pk = dd = 0.0
    for v in R: eq += v; pk = max(pk, eq); dd = max(dd, pk - eq)
    W_ = [v for v in R if v > 0]; L_ = [v for v in R if v <= 0]
    return dict(trades=len(x), per_month=round(len(x) / mo, 2), per_day=round(len(x) / mo / 21.74, 3), total_r=round(sum(R), 2), mean_r=round(sum(R) / len(R), 4),
                pf=round(gw / gl, 3) if gl else None, win=round(100 * len(W_) / len(R), 1), avg_win_r=round(sum(W_) / max(1, len(W_)), 3), avg_loss_r=round(sum(L_) / max(1, len(L_)), 3),
                closed_dd_r=round(dd, 2), return_pct=round(sum(r['net'] for r in x) / 1e5 * 100, 2))


def buyhold():
    buy_hold.run(H, SYM, dict(W, **YEARS)); print('BUYHOLD DONE')


def report():
    rows = native_rows(); out = dict(windows={k: st(rows, *v) for k, v in W.items()}, years={k: st(rows, *v).get('total_r') for k, v in YEARS.items()})
    out['equity_dd_relative_pct'] = buy_hold.relative_equity_dd(H / 'native/nw-XAUUSD-PICK-all/nw-XAUUSD-PICK-all.htm.gz')
    out['native_return_pct'] = round(sum(r['net'] for r in rows) / 1e5 * 100, 2)
    out['standard_windows'] = {w: dict(st(native_rows('PICK', w), a, END), equity_dd_relative_pct=buy_hold.relative_equity_dd(H / f'native/nw-XAUUSD-PICK-{w}/nw-XAUUSD-PICK-{w}.htm.gz'))
                               for w, a in (('6m', '2026-05-28'), ('1y', '2025-11-28'), ('3y', '2023-11-28'), ('5y', '2021-11-28'))}
    # engine vs native for the pick
    F = json.loads((H / 'FINAL.json').read_text()); D = E.Data(); tr = E.run(D, F['pick']['cfg'], START, END)
    ek = {(datetime.fromtimestamp(int(o), timezone.utc).strftime('%Y-%m-%d'), int(s)) for o, s in zip(tr['op'], tr['side'])}
    out['engine_parity'] = dict(native=len(rows), engine=len(tr['r']), same_day_side_pct=round(100 * sum((r['open_time'][:10], r['side']) in ek for r in rows) / len(rows), 1),
                                native_r=round(sum(r['r'] for r in rows), 1), engine_r=round(float(tr['r'].sum()), 1))
    R = [r['r'] for r in rows]
    tw = robustness.three_monte_carlo(R, runs=1000, seed=20261104); tw1 = robustness.three_monte_carlo(R, runs=1000, seed=20261104, horizon=round(len(R) / 7.9))
    out['three_way_full'] = tw; out['three_way_one_year'] = tw1
    out['cost_stress'] = robustness.cost_stress(R, [r['cost_r'] for r in rows])
    out['best_day'] = robustness.dependence(rows, value='r', time='close_time')
    # random-entry control: native result + engine stop / target / hold for the same entries (matched by minute and side)
    emap = {(datetime.fromtimestamp(int(o), timezone.utc).strftime('%Y-%m-%dT%H:%M'), int(s)): (float(d), float(abs(tp - lv)) if tp else None)
            for o, s, d, tp, lv in zip(tr['op'], tr['side'], tr['dist'], tr['tp'], tr['level'])}
    m15 = D.bars('M15'); bars = list(zip(m15['bt'].tolist(), m15['O'].tolist(), m15['H'].tolist(), m15['L'].tolist(), m15['C'].tolist()))
    ctrl = {}
    for w, (a, b) in W.items():
        if w == 'all': continue
        tl = []
        for r in rows:
            if not (a <= r['open_time'][:10] < b): continue
            k = (r['open_time'][:16], r['side'])
            if k not in emap: continue
            d, tg = emap[k]; o = E.ep(r['open_time']); c = E.ep(r['close_time'])
            tl.append(dict(open_epoch=o, side=r['side'], stop=d, target=tg, hold_seconds=c - o, r=r['r']))
        cr = float(np.mean([r['cost_r'] for r in rows]))
        ctrl[w] = dict(matched=len(tl), **{k: v for k, v in robustness.random_entry_control(tl, [x for x in bars if E.ep(a) - 86400 * 10 <= x[0] < E.ep(b) + 86400 * 10], copies=200, cost_r=cr).items()})
    out['random_entry'] = ctrl
    # deflated Sharpe on daily R (weekdays with zero-trade days kept)
    days = defaultdict(float)
    for r in rows: days[r['close_time'][:10]] += r['r']
    allday = [d.strftime('%Y-%m-%d') for d in (datetime.fromisoformat(START) + np.timedelta64(i, 'D').astype(object) for i in range((datetime.fromisoformat(END) - datetime.fromisoformat(START)).days)) if d.weekday() < 5]
    tested = json.loads((H / 'FINAL.json').read_text())['configurations_tested']
    out['sharpe'] = dict(tested_configurations=tested, **calyx_pipeline.sharpe_statistics([days.get(d, 0.0) for d in allday], tested, 252))
    try: out['buy_hold'] = {k: {x: buy_hold.load(H, SYM, k)[x] for x in ('return_pct', 'max_dd_pct')} for k in list(W) + list(YEARS)}
    except Exception as e: out['buy_hold'] = f'not available: {e}'
    out['gates'] = dict(mc_resample=tw['resample']['red_pct'] <= 5, mc_randomize=tw['randomize']['both']['red_pct'] <= 10, cost_2x=out['cost_stress']['multiples']['2x']['total'] > 0,
                        random_entry={w: v.get('p_value') for w, v in ctrl.items()}, best_day=out['best_day'].get('verdict'))
    (H / 'STAGE6.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for k in ('windows', 'years', 'standard_windows', 'engine_parity', 'cost_stress', 'random_entry', 'sharpe', 'buy_hold', 'gates', 'native_return_pct', 'equity_dd_relative_pct'):
        v = out[k]
        if k == 'random_entry': v = {w: {x: y for x, y in d.items() if x in ('matched', 'p_value', 'real_mean_r', 'copies_mean_r', 'verdict')} for w, d in v.items()}
        print(k, json.dumps(v, default=str)[:1500])
    print('MC full', {x: tw[x]['red_pct'] if 'red_pct' in tw[x] else None for x in ('resample',)}, tw['randomize']['both']['red_pct'], 'reshuffle', {k: tw['reshuffle'].get(k) for k in ('clumped', 'real_dd_pct_rank', 'plan_dd')})
    print('MC 1y', tw1['resample']['red_pct'], tw1['randomize']['both']['red_pct'])


if __name__ == '__main__':
    {'buyhold': buyhold, 'report': report}[sys.argv[1]]()
