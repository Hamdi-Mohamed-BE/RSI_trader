"""Turnaround Tuesday on US30.exm1 / USTEC.exm1 raw test (RULES.md, frozen 2026-12-24); copy of the DE40 study. Run from AAA EAs/EA store: uv run python "<this>" ea | native | report"""
import gzip, importlib.util, json, os, shutil, subprocess, sys, time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PACKAGE = H.parent; sys.path.insert(0, str(PACKAGE.parent / 'Calyx Research Pipeline'))
import buy_hold, data_split, robustness  # noqa: E402
SRC = H / 'EA/Turnaround Tuesday Research EA.mq5'; EX5 = SRC.with_suffix('.ex5'); SYM = sys.argv[3] if len(sys.argv) > 3 else 'US30.exm1'; COM = {'US30.exm1': 0.626, 'USTEC.exm1': 0.625}[SYM]; DEP = 10000
START, END = '2020-01-01', '2026-12-19'; SPLIT = data_split.research_split(START, END)
WINDOWS = {k: (SPLIT[n]['start'], SPLIT[n]['end_exclusive']) for k, n in (('dev', 'development'), ('val', 'validation'), ('oos', 'oos'))}
WINDOWS.update(all=(START, END), last12m=('2025-12-19', END))
STD = {'all': START}   # one run per variant, windows sliced from it (RULES.md)
YEARS = [(str(y), (f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else END)) for y in range(2020, 2027)]
M4 = False; NAT = 'native'   # Model 1 on M1 bars (24 h custom symbols)
dot = lambda s: s.replace('-', '.')  # noqa: E731
G10 = {'InpEntryWeekday': '1', 'InpUseSMA': 'true'}
V = {'G10_MAIN': G10, 'G10_OTHERDAY2': dict(G10, InpEntryWeekday='2'), 'G10_OTHERDAY3': dict(G10, InpEntryWeekday='3'), 'G10_OTHERDAY4': dict(G10, InpEntryWeekday='4'), 'G10_NOSMA': dict(G10, InpUseSMA='false')}


def harness():
    s = importlib.util.spec_from_file_location('nw', PACKAGE / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / NAT; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    real = subprocess.Popen

    class Waiting:   # since the MT5 build update the launched terminal restarts itself once: wait until no isolated terminal is left
        def __init__(self, *a, **k): self.p = real(*a, **k); self.returncode = None
        def wait(self, timeout=None):
            t0 = time.time(); self.p.wait(timeout=timeout); time.sleep(5)
            while b.isolated_running():
                if timeout and time.time() - t0 > timeout: raise subprocess.TimeoutExpired('terminal64', timeout)
                time.sleep(3)
            self.returncode = self.p.returncode; return self.returncode
    import types; b.subprocess = types.SimpleNamespace(**{k: getattr(subprocess, k) for k in dir(subprocess) if not k.startswith('__')}); b.subprocess.Popen = Waiting
    return b


def ea():
    editor = harness().TESTER / 'MetaEditor64.exe'; log = SRC.with_suffix('.compile.log'); t = time.time()
    subprocess.run(f'"{editor}" /portable /compile:"{SRC}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    r = log.read_bytes(); txt = r.decode('utf-16' if r.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'); print(txt[-400:])
    assert '0 errors, 0 warnings' in txt and EX5.stat().st_mtime >= t - 2; print('COMPILED')


def native():
    b = harness(); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxIdxTT'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'tt.ex5')
    only = sys.argv[2].split(',') if len(sys.argv) > 2 and sys.argv[2] != 'all' else list(V)
    for k in only:
        b.CONFIG.update(model=4 if M4 else 1, end_date=dot(END), periods={w: dot(a) for w, a in STD.items()}, deposit=DEP, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=21600, period='M1', expert_dir='CalyxIdxTT', expert_file='tt.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': V[k]}})
        for attempt in range(3):
            try:
                for w in STD: b.run_case(SYM, k, w)
                break
            except SystemExit: print('RETRY' if attempt < 2 else 'CASE FAILED', k, flush=True); time.sleep(60)
        print('DONE', k, flush=True)
    if 'nobh' not in sys.argv:
        try: buy_hold.load(H, SYM, 'all')
        except Exception:
            try: buy_hold.run(H, SYM, {w: (a, END) for w, a in STD.items()})
            except Exception as e: print('BUYHOLD FAILED', repr(e)[:200], flush=True)
    print('NATIVE DONE', flush=True)


def rows_of(k, w='all'):
    T = sorted(json.loads(gzip.open(H / NAT / f'nw-{SYM}-{k}-{w}' / 'trades.json.gz').read()), key=lambda t: t['close_time']); bal = float(DEP); out = []
    for t in T:
        net = t['net_profit'] - COM * t['volume']; out.append(dict(o=t['open_time'], c=t['close_time'], r=net / 100.0, net=net, cost_r=(abs(t['total_costs']) + COM * t['volume']) / 100.0, side=t['side'],   # 1R = $100 fixed (no stop)
                        why=(t.get('exit_comment') or '').lower())); bal += net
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
                win_loss_ratio=round((sum(W) / max(1, len(W))) / abs(sum(L) / max(1, len(L))), 2) if L and W else None,
                closed_dd_r=round(dd, 1), worst_day_r=round(min(days.values()), 2), without_best5=round(tot - sum(sorted(days.values(), reverse=True)[:5]), 1))


def report():
    out = dict(windows=WINDOWS, variants={}, missing=[])
    for k in V:
        d = H / NAT / f'nw-{SYM}-{k}-all'
        if not (d / 'trades.json.gz').exists(): out['missing'].append(k); continue
        rows = rows_of(k); ex = defaultdict(int)
        for r in rows: ex['tp' if r['why'].startswith('tp') else 'sl' if r['why'].startswith('sl') else 'other'] += 1
        rv = [r['r'] for r in rows]
        out['variants'][k] = dict(windows={w: stats(rows, *v) for w, v in WINDOWS.items()}, years={y: stats(rows, *v).get('total_r') for y, v in YEARS}, exits=dict(ex),
                                  native_return_pct=round(sum(r['net'] for r in rows) / DEP * 100, 2), equity_dd_relative_pct=buy_hold.relative_equity_dd(d / f'{d.name}.htm.gz'),
                                  three_way=robustness.three_monte_carlo(rv, runs=1000, seed=20261104), cost_stress=robustness.cost_stress(rv, [r['cost_r'] for r in rows]))
    try: out['buy_hold'] = {w: {x: buy_hold.load(H, SYM, w)[x] for x in ('return_pct', 'max_dd_pct')} for w in WINDOWS}
    except Exception as e: out['buy_hold'] = f'not available: {e}'
    Vv = out['variants']
    for idea in ('G10',):
        if f'{idea}_MAIN' not in Vv: continue
        g = Vv[f'{idea}_MAIN']; w = g['windows']; t = g['three_way']
        g['gate'] = dict(pf=(w['all']['pf'] or 0) >= 1.15, dev_val=w['dev']['total_r'] > 0 and w['val']['total_r'] > 0, without_best5=w['all']['without_best5'] > 0,
                         frequency=w['all']['per_month'] >= 1, controls=all(w['all']['total_r'] > Vv[c]['windows']['all']['total_r'] for c in (f'{idea}_OTHERDAY2', f'{idea}_OTHERDAY3', f'{idea}_OTHERDAY4', f'{idea}_NOSMA') if c in Vv),
                         mc=t['resample']['red_pct'] <= 5 and t['randomize']['both']['red_pct'] <= 10, cost2x=g['cost_stress']['multiples']['2x']['total'] > 0)
        g['passes'] = all(g['gate'].values())
        if not all(c in Vv for c in (f'{idea}_OTHERDAY2', f'{idea}_OTHERDAY3', f'{idea}_OTHERDAY4', f'{idea}_NOSMA')): g['gate']['controls'] = 'not run'
    (H / f'RESULTS-{SYM}.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for k, v in Vv.items(): print(k, v['windows']['all'], v['native_return_pct'], v['equity_dd_relative_pct'], v.get('gate'))


def report_std():
    out = dict(end_exclusive=END, windows=STD, variants={}, missing=[])
    for k in V:
        out['variants'][k] = {}
        for w, a in STD.items():
            d = H / NAT / f'nw-{SYM}-{k}-{w}'
            if not (d / 'trades.json.gz').exists(): out['missing'].append(f'{k}-{w}'); continue
            rows = rows_of(k, w); rv = [r['r'] for r in rows]; ex = defaultdict(int)
            for r in rows: ex['tp' if r['why'].startswith('tp') else 'sl' if r['why'].startswith('sl') else 'day close/other'] += 1
            out['variants'][k][w] = dict(stats(rows, a, END), native_return_pct=round(sum(r['net'] for r in rows) / DEP * 100, 2),
                                         equity_dd_relative_pct=buy_hold.relative_equity_dd(d / f'{d.name}.htm.gz'), exits=dict(ex),
                                         years={y: stats(rows, *v).get('total_r') for y, v in YEARS if v[1] > a},
                                         three_way=(lambda t: dict(resample_red=t['resample']['red_pct'], randomize_red=t['randomize']['both']['red_pct']))(robustness.three_monte_carlo(rv, runs=1000, seed=20261104)) if w in ('3y', '5y') else None,
                                         cost_2x=(lambda c: dict(total_2x=c['multiples']['2x']['total'], breakeven_multiple=c['breakeven_multiple']))(robustness.cost_stress(rv, [r['cost_r'] for r in rows])))
    try: out['buy_hold'] = {w: {x: buy_hold.load(H, SYM, w)[x] for x in ('return_pct', 'max_dd_pct')} for w in STD}
    except Exception as e: out['buy_hold'] = f'not available: {e}'
    (H / ('RESULTS_STD_M4.json' if M4 else 'RESULTS_STD.json')).write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for k, v in out['variants'].items():
        for w, x in v.items(): print(k, w, {i: x[i] for i in ('trades', 'per_month', 'per_day', 'native_return_pct', 'pf', 'win', 'win_loss_ratio', 'total_r', 'closed_dd_r', 'equity_dd_relative_pct', 'without_best5', 'cost_2x', 'three_way')})
    print('BUY_HOLD', out['buy_hold'])


if __name__ == '__main__':
    {'ea': ea, 'native': native, 'report': report, 'std': report_std}[sys.argv[1]]()
