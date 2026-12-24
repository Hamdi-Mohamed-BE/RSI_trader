"""FX month-end hedge flows raw test (RULES.md, frozen 2026-12-21). Run from AAA EAs/EA store: uv run python "<this>" ea | native | report"""
import gzip, importlib.util, json, os, shutil, subprocess, sys, time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PACKAGE = H.parent; sys.path.insert(0, str(PACKAGE.parent / 'Calyx Research Pipeline'))
import buy_hold, data_split, robustness  # noqa: E402
SRC = H / 'EA/FX Month End Hedge Research EA.mq5'; EX5 = SRC.with_suffix('.ex5'); DEP = 10000
START, END = '2020-01-01', '2026-12-19'; SPLIT = data_split.research_split(START, END)
WINDOWS = {k: (SPLIT[n]['start'], SPLIT[n]['end_exclusive']) for k, n in (('dev', 'development'), ('val', 'validation'), ('oos', 'oos'))}
WINDOWS.update(all=(START, END), last12m=('2025-12-19', END))
STD = {'all': START}   # one run per variant, windows sliced from it (RULES.md)
YEARS = [(str(y), (f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else END)) for y in range(2020, 2027)]
M4 = '--m4' in sys.argv; NAT = 'native-m4' if M4 else 'native'
dot = lambda s: s.replace('-', '.')  # noqa: E731
V = {'MAIN_EURUSD': ('EURUSD', {}), 'MAIN_GBPUSD': ('GBPUSD', {}), 'MAIN_USDJPY': ('USDJPY', {}),
     'LOCAL_EURUSD': ('EURUSD', {'InpSignalMode': '1', 'InpLocalIndex': 'DE30'}), 'LOCAL_GBPUSD': ('GBPUSD', {'InpSignalMode': '1', 'InpLocalIndex': 'UK100'}),
     'EVERYDAY_EURUSD': ('EURUSD', {'InpMode': '1'}), 'EVERYDAY_GBPUSD': ('GBPUSD', {'InpMode': '1'}),
     'RAND1_EURUSD': ('EURUSD', {'InpMode': '2', 'InpSeed': '1'}), 'RAND2_EURUSD': ('EURUSD', {'InpMode': '2', 'InpSeed': '2'}),
     'RAND1_GBPUSD': ('GBPUSD', {'InpMode': '2', 'InpSeed': '1'}), 'RAND2_GBPUSD': ('GBPUSD', {'InpMode': '2', 'InpSeed': '2'}),
     'POST_EURUSD': ('EURUSD', {'InpMode': '3'}), 'POST_GBPUSD': ('GBPUSD', {'InpMode': '3'}),
     'THRESH_EURUSD': ('EURUSD', {'InpThreshold': '0.02'}), 'THRESH_GBPUSD': ('GBPUSD', {'InpThreshold': '0.02'})}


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
    dest = b.TESTER / 'MQL5/Experts/CalyxFXMEH'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'meh.ex5')
    only = [a for a in sys.argv[2:] if not a.startswith('-')]; only = only[0].split(',') if only else list(V)
    for k in only:
        sym, inp = V[k]
        b.CONFIG.update(model=4 if M4 else 1, end_date=dot(END), periods={w: dot(a) for w, a in STD.items()}, deposit=DEP, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=21600, period='M1', expert_dir='CalyxFXMEH', expert_file='meh.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': inp}})
        for attempt in range(3):
            try:
                for w in STD: b.run_case(sym, k, w)
                break
            except SystemExit: print('RETRY' if attempt < 2 else 'CASE FAILED', k, flush=True); time.sleep(60)
        print('DONE', k, flush=True)
    print('NATIVE DONE', flush=True)


def rows_of(k, nat=None):
    sym = V[k][0]; T = sorted(json.loads(gzip.open(H / (nat or NAT) / f'nw-{sym}-{k}-all' / 'trades.json.gz').read()), key=lambda t: t['close_time']); bal = float(DEP); out = []
    for t in T:
        one = bal * 0.01
        out.append(dict(o=t['open_time'], c=t['close_time'], r=t['net_profit'] / one, net=t['net_profit'], cost_r=abs(t['total_costs']) / one, side=t['side'],
                        why=(t.get('exit_comment') or '').lower(), sym=sym)); bal += t['net_profit']
    return out


def stats(rows, a, b_):
    x = [r for r in rows if a <= r['o'][:10] < b_]
    if not x: return dict(trades=0)
    gw = sum(r['r'] for r in x if r['r'] > 0); gl = -sum(r['r'] for r in x if r['r'] < 0); eq = pk = dd = 0.0; days = defaultdict(float)
    for r in sorted(x, key=lambda r: r['c']): eq += r['r']; pk = max(pk, eq); dd = max(dd, pk - eq); days[r['c'][:10]] += r['r']
    mo = (datetime.fromisoformat(b_) - datetime.fromisoformat(a)).days / 30.4375; tot = sum(r['r'] for r in x)
    W = [r['r'] for r in x if r['r'] > 0]; L = [r['r'] for r in x if r['r'] <= 0]
    return dict(trades=len(x), per_month=round(len(x) / mo, 2), per_day=round(len(x) / mo / 21.74, 3), total_r=round(tot, 1), mean_r=round(tot / len(x), 4), pf=round(gw / gl, 3) if gl else None,
                win=round(100 * len(W) / len(x), 1), avg_win_r=round(sum(W) / max(1, len(W)), 3), avg_loss_r=round(sum(L) / max(1, len(L)), 3),
                closed_dd_r=round(dd, 1), worst_day_r=round(min(days.values()), 2), without_best5=round(tot - sum(sorted(days.values(), reverse=True)[:5]), 1),
                stops=sum(r['why'].startswith('sl') for r in x))


def report():
    out = dict(windows=WINDOWS, variants={}, missing=[])
    rows = {}
    for k in V:
        d = H / NAT / f'nw-{V[k][0]}-{k}-all'
        if not (d / 'trades.json.gz').exists(): out['missing'].append(k); continue
        rows[k] = rows_of(k)
    for k, rr in list(rows.items()) + [('MAIN_EUR+GBP', rows.get('MAIN_EURUSD', []) + rows.get('MAIN_GBPUSD', []))]:
        if not rr: continue
        rv = [r['r'] for r in sorted(rr, key=lambda r: r['c'])]
        out['variants'][k] = dict(windows={w: stats(rr, *v) for w, v in WINDOWS.items()}, years={y: stats(rr, *v).get('total_r') for y, v in YEARS},
                                  native_return_pct=round(sum(r['net'] for r in rr) / DEP * 100, 2) if '+' not in k else None,
                                  three_way=(lambda t: dict(resample_red=t['resample']['red_pct'], randomize_red=t['randomize']['both']['red_pct']))(robustness.three_monte_carlo(rv, runs=1000, seed=20261104)),
                                  cost_2x=(lambda c: dict(total_2x=c['multiples']['2x']['total'], breakeven_multiple=c['breakeven_multiple']))(robustness.cost_stress(rv, [r['cost_r'] for r in sorted(rr, key=lambda r: r['c'])])))
    (H / ('RESULTS_M4.json' if M4 else 'RESULTS.json')).write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for k, v in out['variants'].items():
        w = v['windows']; print(f"{k:16}", {i: w['all'].get(i) for i in ('trades', 'per_month', 'total_r', 'pf', 'win', 'closed_dd_r', 'without_best5', 'stops')}, 'dev/val/oos', [w[s].get('total_r') for s in ('dev', 'val', 'oos')], v['three_way'], v['cost_2x'], v['native_return_pct'])
    print('missing', out['missing'])


if __name__ == '__main__':
    {'ea': ea, 'native': native, 'report': report}[sys.argv[1]]()
