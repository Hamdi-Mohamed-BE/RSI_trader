"""USDJPY Bollinger 80 breakout raw test (RULES.md, frozen 2026-12-25). Run from AAA EAs/EA store: uv run python "<this>" ea | native [K1,K2] | report"""
import gzip, importlib.util, json, os, shutil, subprocess, sys, time
from datetime import datetime
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PACKAGE = H.parent; sys.path.insert(0, str(PACKAGE.parent / 'Calyx Research Pipeline'))
import data_split  # noqa: E402
SRC = H / 'EA/USDJPY Bollinger 80 Raw.mq5'; EX5 = SRC.with_suffix('.ex5'); DEP = 100000; SYM = 'USDJPY.exm1'
START, END = '2020-01-01', '2026-12-19'; SPLIT = data_split.research_split(START, END)
WINDOWS = {'all': (START, END)}; WINDOWS.update({k: (SPLIT[n]['start'], SPLIT[n]['end_exclusive']) for k, n in (('dev', 'development'), ('val', 'validation'), ('oos', 'oos'))}); WINDOWS['last12m'] = ('2025-12-19', END)
YEARS = [str(y) for y in range(2020, 2027)]
dot = lambda s: s.replace('-', '.')  # noqa: E731
V = {'MAIN': {}, 'LONG': dict(InpSide='1'), 'SHORT': dict(InpSide='-1'), 'FRESH': dict(InpFresh='true'),
     'RND1': dict(InpSide='9', InpSeed='1'), 'RND2': dict(InpSide='9', InpSeed='2')}


def harness():
    s = importlib.util.spec_from_file_location('dax', PACKAGE / 'DAX 5am Box Raw 2026-12-23/study.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    m.H = H; m.NAT = 'native'; return m.harness()


def ea():
    editor = harness().TESTER / 'MetaEditor64.exe'; log = SRC.with_suffix('.compile.log'); t = time.time()
    subprocess.run(f'"{editor}" /portable /compile:"{SRC}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    r = log.read_bytes(); txt = r.decode('utf-16' if r.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'); print(txt[-300:])
    assert '0 errors, 0 warnings' in txt and EX5.stat().st_mtime >= t - 2; print('COMPILED')


def native():
    b = harness(); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxBB80'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'bb80.ex5')
    only = sys.argv[2].split(',') if len(sys.argv) > 2 else ['MAIN']
    for k in only:
        b.CONFIG.update(model=1, end_date=dot(END), periods={'all': dot(START)}, deposit=DEP, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=7200, period='M30', expert_dir='CalyxBB80', expert_file='bb80.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': dict(V[k], InpLots='1.0')}})
        for attempt in range(3):
            try: b.run_case(SYM, k, 'all'); break
            except SystemExit: print('RETRY' if attempt < 2 else 'CASE FAILED', k, flush=True); time.sleep(30)
        print('DONE', k, flush=True)


def rows(k):
    p = H / 'native' / f'nw-{SYM}-{k}-all' / 'trades.json.gz'
    if not p.exists(): return None
    out = []
    for t in json.loads(gzip.open(p).read()):
        s = 1 if t['side'] in ('Long', 'Buy') else -1
        out.append(dict(op=t['open_time'], cl=t['close_time'], r=t['net_profit'] / 1000.0, gr=s * (t['close_price'] - t['open_price']) / t['open_price'] * 100,
                        usd=t['net_profit'], swap=t['swap'], side=s, wd=datetime.fromisoformat(t['open_time']).weekday(),
                        hold_h=(datetime.fromisoformat(t['close_time']) - datetime.fromisoformat(t['open_time'])).total_seconds() / 3600))
    return sorted(out, key=lambda x: x['op'])


def stats(L, a, b):
    L = [x for x in L if a <= x['op'][:10] < b]; n = len(L)
    months = max((datetime.fromisoformat(b) - datetime.fromisoformat(a)).days / 30.437, 1e-9); days = months * 30.437 * 5 / 7
    if not n: return dict(n=0)
    w = sum(x['r'] for x in L if x['r'] > 0); l = -sum(x['r'] for x in L if x['r'] < 0); eq = pk = dd = 0.0
    for x in L: eq += x['r']; pk = max(pk, eq); dd = max(dd, pk - eq)
    wins = [x['usd'] for x in L if x['usd'] > 0]; loss = [x['usd'] for x in L if x['usd'] <= 0]
    best5 = sorted(L, key=lambda x: -x['r'])[:5]
    return dict(n=n, per_month=round(n / months, 2), per_day=round(n / days, 3), win=round(100 * len(wins) / n, 1), R=round(sum(x['r'] for x in L), 2), gross_R=round(sum(x['gr'] for x in L), 2),
                pf=round(w / l, 2) if l else None, avgR=round(sum(x['r'] for x in L) / n, 4), ddR=round(dd, 2), usd=round(sum(x['usd'] for x in L)), swap=round(sum(x['swap'] for x in L)),
                avg_win=round(sum(wins) / len(wins)) if wins else 0, avg_loss=round(sum(loss) / len(loss)) if loss else 0, R_wo_best5=round(sum(x['r'] for x in L) - sum(x['r'] for x in best5), 2),
                hold_h_median=round(sorted(x['hold_h'] for x in L)[n // 2], 1))


def report():
    out = {}
    for k in V:
        L = rows(k)
        if L is None: continue
        out[k] = dict(windows={w: stats(L, *ab) for w, ab in WINDOWS.items()}, years={y: stats(L, f'{y}-01-01', f'{int(y) + 1}-01-01' if y != '2026' else END) for y in YEARS},
                      sides={'long': stats([x for x in L if x['side'] > 0], START, END), 'short': stats([x for x in L if x['side'] < 0], START, END)},
                      weekdays={d: sum(1 for x in L if x['wd'] == i) for i, d in enumerate('Mon Tue Wed Thu Fri Sat Sun'.split())})
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for k, v in out.items():
        print(k, json.dumps(v['windows']['all']), '| dev', v['windows']['dev'].get('R'), 'val', v['windows']['val'].get('R'), 'oos', v['windows']['oos'].get('R'), '12m', v['windows']['last12m'].get('R'),
              '| years', {y: s.get('R') for y, s in v['years'].items()}, '| L/S', v['sides']['long'].get('R'), v['sides']['short'].get('R'), '| wd', v['weekdays'])


if __name__ == '__main__': {'ea': ea, 'native': native, 'report': report}[sys.argv[1]]()
