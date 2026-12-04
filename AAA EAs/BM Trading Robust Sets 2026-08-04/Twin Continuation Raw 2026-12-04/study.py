"""Twin Continuation raw test (RULES.md, frozen 2026-12-04). Run from AAA EAs/EA store: uv run python "<this>" ea | native [variants] | prob | report"""
import gzip, importlib.util, json, os, shutil, subprocess, sys, time
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np

os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PACKAGE = H.parent; sys.path.insert(0, str(PACKAGE.parent / 'Calyx Research Pipeline'))
import buy_hold, data_split, robustness  # noqa: E402
SRC = H / 'EA/Twin Continuation Research EA.mq5'; EX5 = SRC.with_suffix('.ex5'); SYM = 'USTEC'; DEP = 10000
START, END = '2019-07-16', '2026-11-28'; SPLIT = data_split.research_split(START, END)
WINDOWS = {k: (SPLIT[n]['start'], SPLIT[n]['end_exclusive']) for k, n in (('dev', 'development'), ('val', 'validation'), ('oos', 'oos'))}
WINDOWS.update(all=(START, END))
STD = {'6m': '2026-05-28', '1y': '2025-11-28', '3y': '2023-11-28', '5y': '2021-11-28'}
YEARS = [(str(y), (f'{y}-01-01' if y > 2019 else START, f'{y + 1}-01-01' if y < 2026 else END)) for y in range(2019, 2027)]
dot = lambda s: s.replace('-', '.')  # noqa: E731
PF = H / 'RANDOM_PROB.json'


def variants():
    R = dict(InpSizeMode='1', InpRiskPercent='1.0')  # owner 2026-12-04: 1% risk per idea, no fixed-lot version
    V = {'BOTH': dict(R), 'SWING': dict(R, InpMomentum='false'), 'MOM': dict(R, InpSwing='false'),
         'RAND1': dict(R, InpRandomDirection='true', InpSeed='1'), 'RAND2': dict(R, InpRandomDirection='true', InpSeed='2')}
    return V


def harness():
    s = importlib.util.spec_from_file_location('nw', PACKAGE / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def ea():
    editor = harness().TESTER / 'MetaEditor64.exe'; log = SRC.with_suffix('.compile.log'); t = time.time()
    subprocess.run(f'"{editor}" /portable /compile:"{SRC}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    r = log.read_bytes(); txt = r.decode('utf-16' if r.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'); print(txt[-400:])
    assert '0 errors, 0 warnings' in txt and EX5.stat().st_mtime >= t - 2; print('COMPILED')


def native():
    b = harness(); assert not b.isolated_running(), 'tester busy'; V = variants()
    dest = b.TESTER / 'MQL5/Experts/CalyxTwinCont'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'twincont.ex5')
    only = sys.argv[2].split(',') if len(sys.argv) > 2 else list(V)
    for k in only:
        per = dict(all=START)
        b.CONFIG.update(model=4, end_date=dot(END), periods={w: dot(a) for w, a in per.items()}, deposit=DEP, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=21600, period='M1', expert_dir='CalyxTwinCont', expert_file='twincont.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': V[k]}})
        for w in per:
            for attempt in range(3):
                try: b.run_case(SYM, k, w); break
                except SystemExit: print('RETRY' if attempt < 2 else 'CASE FAILED', k, w, flush=True); time.sleep(60)
        print('DONE', k, flush=True)
    print('NATIVE DONE', flush=True)


def trades(k, w='all'):
    return sorted(json.loads(gzip.open(H / 'native' / f'nw-{SYM}-{k}-{w}' / 'trades.json.gz').read()), key=lambda t: t['close_time'])


def prob():
    """p = MAIN entries / MAIN flat decision days (weekdays not held overnight into, approx: weekdays minus held weekdays after the entry day)."""
    T = trades('MAIN'); d0, d1 = datetime.fromisoformat(START), datetime.fromisoformat(END)
    wd = sum(1 for i in range((d1 - d0).days) if (d0 + timedelta(days=i)).weekday() < 5); held = 0
    for t in T:
        a = datetime.fromisoformat(t['open_time'][:10]); c = datetime.fromisoformat(t['close_time'][:10])
        held += sum(1 for i in range(1, (c - a).days + 1) if (a + timedelta(days=i)).weekday() < 5)
    flat = wd - held; out = dict(entries=len(T), weekdays=wd, held_weekdays=held, flat_decision_days=flat, p=len(T) / flat)
    PF.write_text(json.dumps(out, indent=1), encoding='utf-8'); print(out)


def rows_of(k, w='all'):
    bal = float(DEP); out = []
    for t in trades(k, w):
        u = 0.01 * bal
        out.append(dict(o=t['open_time'], c=t['close_time'], r=t['net_profit'] / u, setup=t.get('entry_comment', ''), net=t['net_profit'], cost_r=abs(t['total_costs']) / u,
                        swap=t.get('swap', 0.0), hold_d=(datetime.fromisoformat(t['close_time'][:19]) - datetime.fromisoformat(t['open_time'][:19])).total_seconds() / 86400)); bal += t['net_profit']
    return out


def stats(rows, a, b_):
    x = [r for r in rows if a <= r['o'][:10] < b_]
    if not x: return dict(trades=0)
    gw = sum(r['r'] for r in x if r['r'] > 0); gl = -sum(r['r'] for r in x if r['r'] < 0); eq = pk = dd = 0.0; days = defaultdict(float)
    for r in x: eq += r['r']; pk = max(pk, eq); dd = max(dd, pk - eq); days[r['c'][:10]] += r['r']
    mo = (datetime.fromisoformat(b_) - datetime.fromisoformat(a)).days / 30.4375; tot = sum(r['r'] for r in x)
    W = [r['r'] for r in x if r['r'] > 0]; L = [r['r'] for r in x if r['r'] <= 0]
    return dict(trades=len(x), per_month=round(len(x) / mo, 2), per_day=round(len(x) / mo / 21.74, 3), total_r=round(tot, 1), mean_r=round(tot / len(x), 4), pf=round(gw / gl, 3) if gl else None,
                win=round(100 * len(W) / len(x), 1), avg_win_r=round(sum(W) / max(1, len(W)), 3), avg_loss_r=round(sum(L) / max(1, len(L)), 3),
                closed_dd_r=round(dd, 1), worst_day_r=round(min(days.values()), 2), without_best5=round(tot - sum(sorted(days.values(), reverse=True)[:5]), 1),
                median_hold_days=round(float(np.median([r['hold_d'] for r in x])), 2), swap=round(sum(r['swap'] for r in x), 0), net=round(sum(r['net'] for r in x), 0))


def report():
    V = variants(); out = dict(windows=WINDOWS, random_prob=json.loads(PF.read_text()) if PF.exists() else None, variants={}, standard={}, missing=[])
    for k in V:
        d = H / 'native' / f'nw-{SYM}-{k}-all'
        if not (d / 'trades.json.gz').exists(): out['missing'].append(k); continue
        rows = rows_of(k); rv = [r['r'] for r in rows]
        out['variants'][k] = dict(windows={w: stats(rows, *v) for w, v in WINDOWS.items()}, years={y: stats(rows, *v).get('total_r') for y, v in YEARS},
                                  native_return_pct=round(sum(r['net'] for r in rows) / DEP * 100, 1), equity_dd_relative_pct=buy_hold.relative_equity_dd(d / f'{d.name}.htm.gz'),
                                  three_way=robustness.three_monte_carlo(rv, runs=1000, seed=20261104), cost_stress=robustness.cost_stress(rv, [r['cost_r'] for r in rows]))
    for k in out['variants']:
        rows = rows_of(k); out['variants'][k]['standard'] = {w: stats(rows, a, END) for w, a in STD.items()}
        out['variants'][k]['by_setup'] = {s_: {w: stats([r for r in rows if r['setup'].startswith(s_)], *v) for w, v in WINDOWS.items()} for s_ in ('TC_SW', 'TC_MOM')}
    try: out['buy_hold'] = {w: {x: buy_hold.load(H, SYM, w)[x] for x in ('return_pct', 'max_dd_pct')} for w in list(WINDOWS) + list(STD)}
    except Exception as e: out['buy_hold'] = f'not available: {e}'
    Vv = out['variants']
    if 'BOTH' in Vv:
        g = Vv['BOTH']; w = g['windows']; t = g['three_way']
        g['gate'] = dict(pf=(w['all']['pf'] or 0) >= 1.15, dev_val=w['dev']['total_r'] > 0 and w['val']['total_r'] > 0, without_best5=w['all']['without_best5'] > 0,
                         frequency=w['all']['per_month'] >= 1, controls=all(w['all']['total_r'] > Vv[c]['windows']['all']['total_r'] for c in ('RAND1', 'RAND2') if c in Vv),
                         mc=t['resample']['red_pct'] <= 5 and t['randomize']['both']['red_pct'] <= 10, cost2x=g['cost_stress']['multiples']['2x']['total'] > 0)
        g['passes'] = all(g['gate'].values())
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for k, v in Vv.items():
        print(k, v['windows']['all'], 'ret', v['native_return_pct'], 'eqDD', v['equity_dd_relative_pct'], 'MC', v['three_way']['resample']['red_pct'], v['three_way']['randomize']['both']['red_pct'], v.get('gate'))
        print('   split', {s: (v['windows'][s].get('total_r'), v['windows'][s].get('pf'), v['windows'][s].get('trades')) for s in ('dev', 'val', 'oos')}, 'years', v['years'])
    for k, v in Vv.items():
        print(k, 'STD', {w: (x.get('trades'), x.get('total_r'), x.get('pf')) for w, x in v['standard'].items()})
        print(k, 'SETUP', {s_: {w: (x.get('trades'), x.get('total_r'), x.get('pf'), x.get('win')) for w, x in d_.items()} for s_, d_ in v['by_setup'].items()})
    print('BUY_HOLD', out['buy_hold'], 'missing', out['missing'])


def buyhold():
    buy_hold.run(H, SYM, dict(WINDOWS, **{w: (a, END) for w, a in STD.items()})); print('BUYHOLD DONE')


if __name__ == '__main__':
    {'ea': ea, 'native': native, 'prob': prob, 'report': report, 'buyhold': buyhold}[sys.argv[1]]()
