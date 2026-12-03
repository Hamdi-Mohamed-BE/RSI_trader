"""Fabio NY 30-minute ORB on US100 (RULES.md). Run from AAA EAs/EA store: uv run python "<this>" ea | run | report"""
import gzip, importlib.util, json, os, shutil, subprocess, sys, time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline'))
import buy_hold, data_split, robustness  # noqa: E402
SRC = H / 'EA/Fabio NY ORB.mq5'; START, END = '2019-07-16', '2026-11-28'
V = {'MAIN': {}, 'LONG': dict(InpDirections='1'), 'R2': dict(InpTargetR='2.0'), 'NOTP': dict(InpTargetR='0.0'), 'RAND': dict(InpRandomDirection='true')}


def harness():
    s = importlib.util.spec_from_file_location('nw', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def ea():
    b = harness(); editor = b.TESTER / 'MetaEditor64.exe'; log = SRC.with_suffix('.compile.log'); t = time.time()
    subprocess.run(f'"{editor}" /portable /compile:"{SRC}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    r = log.read_bytes(); txt = r.decode('utf-16' if r.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'); print(txt[-300:])
    assert '0 errors' in txt and SRC.with_suffix('.ex5').stat().st_mtime >= t - 2


def run():
    b = harness(); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxFabio'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(SRC.with_suffix('.ex5'), dest / 'fabio.ex5')
    for k, inp in V.items():
        if (H / 'native' / f'nw-USTEC-{k}-all' / 'trades.json.gz').exists(): continue
        b.CONFIG.update(model=4, end_date=END.replace('-', '.'), periods={'all': START.replace('-', '.')}, deposit=10000, currency='USD', execution_delay_ms=150,
                        profile='Calyx Research Empty', timeout_seconds=21600, period='M5', expert_dir='CalyxFabio', expert_file='fabio.ex5', controls={}, common_inputs={},
                        variants={k: {'label': k, 'inputs': inp}})
        try: b.run_case('USTEC', k, 'all')
        except SystemExit as x: print('run_case exit', x, flush=True)
        print('DONE', k, flush=True)
    print('RUN DONE', flush=True)


def ledger(k):
    T = sorted(json.loads(gzip.open(H / 'native' / f'nw-USTEC-{k}-all' / 'trades.json.gz').read()), key=lambda t: t['close_time'])
    return [dict(o=t['open_time'], c=t['close_time'], r=t['net_profit'] / 100.0, side=t['side'], why=(t.get('exit_comment') or '').lower()) for t in T]


def stats(x, a, b_):
    x = [r for r in x if a <= r['o'][:10] < b_]; R = [r['r'] for r in x]
    if not R: return dict(trades=0, r=0.0)
    mo = (datetime.fromisoformat(b_) - datetime.fromisoformat(a)).days / 30.4375
    gw = sum(v for v in R if v > 0); gl = -sum(v for v in R if v < 0); eq = pk = dd = 0.0; day = defaultdict(float)
    for r in x: eq += r['r']; pk = max(pk, eq); dd = max(dd, pk - eq); day[r['c'][:10]] += r['r']
    tot = sum(R)
    return dict(trades=len(R), per_month=round(len(R) / mo, 1), per_day=round(len(R) / mo / 21.74, 2), r=round(tot, 1), pf=round(gw / gl, 2) if gl else None,
                win=round(100 * sum(v > 0 for v in R) / len(R), 1), avg_r=round(tot / len(R), 3), closed_dd_r=round(dd, 1),
                without_best5=round(tot - sum(sorted(day.values(), reverse=True)[:5]), 1))


def report():
    sp = data_split.research_split(START, END)
    W = {'all': (START, END), 'dev': (sp['development']['start'], sp['development']['end_exclusive']), 'val': (sp['validation']['start'], sp['validation']['end_exclusive']),
         'oos': (sp['oos']['start'], sp['oos']['end_exclusive']), 'last12m': ('2025-11-28', END)}
    out = dict(windows=W)
    for k in V:
        A = ledger(k); yrs = defaultdict(float)
        for r in A: yrs[r['o'][:4]] += r['r']
        mc = robustness.three_monte_carlo([r['r'] for r in A], runs=1000, seed=20261104)
        exits = defaultdict(int)
        for r in A: exits['tp' if r['why'].startswith('tp') else 'sl' if r['why'].startswith('sl') else 'time'] += 1
        out[k] = dict(win={w: stats(A, *v) for w, v in W.items()}, years={y: round(v, 1) for y, v in sorted(yrs.items())}, exits=dict(exits),
                      mc=dict(resample=mc['resample']['red_pct'], randomize=mc['randomize']['both']['red_pct']))
    m = out['MAIN']; a = m['win']['all']
    m['gate'] = dict(pf=(a['pf'] or 0) >= 1.15, dev=m['win']['dev']['r'] > 0, val=m['win']['val']['r'] > 0, best5=a['without_best5'] > 0, freq=a['per_month'] >= 1,
                     beats_rand=a['r'] > out['RAND']['win']['all']['r'], mc=m['mc']['resample'] <= 5)
    m['pass'] = all(m['gate'].values())
    try: out['buy_hold'] = {w: buy_hold.load(B / 'Video ORB VWAP Ideas Raw 2026-11-09', 'USTEC', w) for w in ('all', 'in_sample', 'oos', 'last_year')}
    except Exception as e: out['buy_hold'] = repr(e)[:100]
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for k in V:
        v = out[k]; a = v['win']['all']
        print(k, a, '| dev', v['win']['dev'].get('r'), 'val', v['win']['val'].get('r'), 'oos', v['win']['oos'].get('r'), v['win']['oos'].get('pf'), '| 12m', v['win']['last12m'].get('r'), v['win']['last12m'].get('pf'), '| exits', v['exits'], '| mc', v['mc'], '| years', v['years'])
    print('GATE', m['gate'], 'PASS', m['pass'])


if __name__ == '__main__':
    {'ea': ea, 'run': run, 'report': report}[sys.argv[1]]()
