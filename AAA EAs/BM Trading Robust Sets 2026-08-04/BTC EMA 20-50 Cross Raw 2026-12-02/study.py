"""BTCUSD H4 EMA 20/50 cross raw test (RULES.md). Run from AAA EAs/EA store: uv run python "<this>" ea | run | report"""
import gzip, importlib.util, json, os, re, shutil, subprocess, sys, time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline'))
import buy_hold, data_split, robustness  # noqa: E402
SRC = H / 'EA/EMA Cross ATR 2R.mq5'; START, END = '2019-01-01', '2026-11-28'; SYM = 'BTCUSD'
V = {'RAW': {}, 'RAND': dict(InpRandomDirection='true'), 'RAW_H1': {}, 'RAND_H1': dict(InpRandomDirection='true'), 'RAW_D1': {}, 'RAND_D1': dict(InpRandomDirection='true')}   # Addendum 1: H1 / D1
TF = lambda k: 'H1' if k.endswith('_H1') else ('D1' if k.endswith('_D1') else 'H4')


def harness():
    s = importlib.util.spec_from_file_location('nw', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def ea():
    b = harness(); editor = b.TESTER / 'MetaEditor64.exe'; log = SRC.with_suffix('.compile.log'); t = time.time()
    subprocess.run(f'"{editor}" /portable /compile:"{SRC}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    r = log.read_bytes(); txt = r.decode('utf-16' if r.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'); print(txt[-200:])
    assert '0 errors' in txt and SRC.with_suffix('.ex5').stat().st_mtime >= t - 2


def run():
    b = harness(); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxEmaCross'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(SRC.with_suffix('.ex5'), dest / 'emacross.ex5')
    for k, inp in V.items():
        if (H / 'native' / f'nw-{SYM}-{k}-all' / 'trades.json.gz').exists(): continue
        b.CONFIG.update(model=1, end_date=END.replace('-', '.'), periods={'all': START.replace('-', '.')}, deposit=1000000, currency='USD', execution_delay_ms=150,
                        profile='Calyx Research Empty', timeout_seconds=7200, period=TF(k), expert_dir='CalyxEmaCross', expert_file='emacross.ex5', controls={}, common_inputs={},
                        variants={k: {'label': k, 'inputs': inp}})
        try: b.run_case(SYM, k, 'all')
        except SystemExit as x: print('run_case exit', x, flush=True)
        print('DONE', k, flush=True)
    try: buy_hold.load(H, SYM, 'all')
    except Exception:
        try: buy_hold.run(H, SYM, {'all': (START, END)})
        except Exception as e: print('BUYHOLD FAILED', repr(e)[:200], flush=True)
    print('RUN DONE', flush=True)


def ledger(k):
    T = sorted(json.loads(gzip.open(H / 'native' / f'nw-{SYM}-{k}-all' / 'trades.json.gz').read()), key=lambda t: t['close_time'])
    out = []
    for t in T:
        m = re.search(r'r=([0-9.]+)', t.get('entry_comment') or ''); risk = float(m.group(1)) * t['volume'] if m else None
        tv = 0.0005 * (t['open_price'] + t['close_price']) * t['volume']
        out.append(dict(o=t['open_time'], c=t['close_time'], net=t['net_profit'], tvnet=t['net_profit'] - tv, risk=risk, side=t['side'], why=(t.get('exit_comment') or '').lower()))
    return out


def stats(x, a, b_, key='net'):
    x = [r for r in x if a <= r['o'][:10] < b_]
    if not x: return dict(trades=0)
    mo = (datetime.fromisoformat(b_) - datetime.fromisoformat(a)).days / 30.4375
    P = [r[key] for r in x]; gw = sum(v for v in P if v > 0); gl = -sum(v for v in P if v < 0); eq = pk = dd = 0.0
    for v in P: eq += v; pk = max(pk, eq); dd = max(dd, pk - eq)
    R = [r[key] / r['risk'] for r in x if r['risk']]
    return dict(trades=len(x), per_month=round(len(x) / mo, 2), per_day=round(len(x) / mo / 30.44, 3), net=round(sum(P)), pf=round(gw / gl, 2) if gl else None,
                win=round(100 * sum(v > 0 for v in P) / len(P), 1), closed_dd=round(dd), r=round(sum(R), 1), avg_r=round(sum(R) / len(R), 3) if R else None)


def report():
    sp = data_split.research_split(START, END)
    W = {'all': (START, END), 'dev': (sp['development']['start'], sp['development']['end_exclusive']), 'val': (sp['validation']['start'], sp['validation']['end_exclusive']),
         'oos': (sp['oos']['start'], sp['oos']['end_exclusive']), 'last12m': ('2025-11-28', END)}
    out = dict(windows=W)
    for k in V:
        A = ledger(k); yrs = defaultdict(float); yrs_tv = defaultdict(float)
        for r in A: yrs[r['o'][:4]] += r['net']; yrs_tv[r['o'][:4]] += r['tvnet']
        Rs = [r['net'] / r['risk'] for r in A if r['risk']]
        mc = robustness.three_monte_carlo(Rs, runs=1000, seed=20261104) if len(Rs) >= 30 else None
        ex = defaultdict(int)
        for r in A: ex['tp' if r['why'].startswith('tp') else 'sl' if r['why'].startswith('sl') else 'reverse/end'] += 1
        out[k] = dict(native={w: stats(A, *v) for w, v in W.items()}, tv_cost={w: stats(A, *v, key='tvnet') for w, v in W.items()},
                      years={y: round(v) for y, v in sorted(yrs.items())}, years_tv={y: round(v) for y, v in sorted(yrs_tv.items())}, exits=dict(ex),
                      mc=dict(resample=mc['resample']['red_pct'], randomize=mc['randomize']['both']['red_pct']) if mc else None)
    try: out['buy_hold'] = buy_hold.load(H, SYM, 'all')
    except Exception as e: out['buy_hold'] = repr(e)[:150]
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8'); print(json.dumps(out, indent=1, default=str)[:6000])


if __name__ == '__main__':
    {'ea': ea, 'run': run, 'report': report}[sys.argv[1]]()
