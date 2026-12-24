"""FX time-of-day reels raw test (RULES.md, frozen 2026-12-24). Run from AAA EAs/EA store: uv run python "<this>" ea | native [K1,K2] | report"""
import gzip, importlib.util, json, os, shutil, subprocess, sys, time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PACKAGE = H.parent; sys.path.insert(0, str(PACKAGE.parent / 'Calyx Research Pipeline'))
import data_split  # noqa: E402
SRC = H / 'EA/FX Time Window Research EA.mq5'; EX5 = SRC.with_suffix('.ex5'); DEP = 100000
START, END = '2020-01-01', '2026-12-19'; SPLIT = data_split.research_split(START, END)
WINDOWS = {'all': (START, END)}; WINDOWS.update({k: (SPLIT[n]['start'], SPLIT[n]['end_exclusive']) for k, n in (('dev', 'development'), ('val', 'validation'), ('oos', 'oos'))}); WINDOWS['last12m'] = ('2025-12-19', END)
YEARS = [str(y) for y in range(2020, 2027)]
dot = lambda s: s.replace('-', '.')  # noqa: E731
V = {'R10': ('EURUSD.exm1', dict(InpMode='0', InpClock='0', InpEntryMin='480', InpExitMin='720', InpDays='12345', InpSide='-1')),
     'R4': ('EURUSD.exm1', dict(InpMode='0', InpClock='1', InpEntryMin='300', InpExitMin='480', InpDays='345', InpSide='-1')),
     'R5': ('EURJPY.exm1', dict(InpMode='0', InpClock='0', InpEntryMin='480', InpExitMin='1200', InpDays='1', InpSide='1')),
     'R5G': ('GBPJPY.exm1', dict(InpMode='0', InpClock='0', InpEntryMin='480', InpExitMin='1200', InpDays='1', InpSide='1')),
     'R12': ('GBPJPY.exm1', dict(InpMode='0', InpClock='1', InpEntryMin='600', InpExitMin='960', InpDays='12345', InpSide='1')),
     'R14': ('USDJPY.exm1', dict(InpMode='0', InpClock='1', InpEntryMin='660', InpExitMin='1015', InpDays='12345', InpSide='1')),
     'R3': ('GBPUSD.exm1', dict(InpMode='1', InpClock='2', InpEntryMin='962', InpExitMin='967', InpDays='12345', InpSide='0'))}
STOPV = {f'{k}_S{s}': (V[k][0], dict(V[k][1], InpStopATR=str(s / 10))) for k in ('R5G', 'R5') for s in (5, 10)}   # 2026-12-24 profile fit: protective stops, fixed before runs
CTRL = {}   # controls for the MAIN survivors (decided after MAIN 2026-12-24: R10 / R14 dropped)
for k, oth in (('R5G', '2345'), ('R5', '2345'), ('R4', '12'), ('R12', None), ('R3', None)):
    sym, inp = V[k]
    for s in (1, 2): CTRL[f'{k}_RND{s}'] = (sym, dict(inp, InpSide='9', InpSeed=str(s)))
    if oth: CTRL[f'{k}_OTH'] = (sym, dict(inp, InpDays=oth))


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
    dest = b.TESTER / 'MQL5/Experts/CalyxFXTime'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'fxtime.ex5')
    allv = dict(V, **CTRL, **STOPV); only = sys.argv[2].split(',') if len(sys.argv) > 2 else list(V)
    for k in only:
        sym, inp = allv[k]
        b.CONFIG.update(model=1, end_date=dot(END), periods={'all': dot(START)}, deposit=DEP, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=7200, period='M1', expert_dir='CalyxFXTime', expert_file='fxtime.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': dict(inp, InpLots='1.0')}})
        for attempt in range(3):
            try: b.run_case(sym, k, 'all'); break
            except SystemExit: print('RETRY' if attempt < 2 else 'CASE FAILED', k, flush=True); time.sleep(30)
        print('DONE', k, flush=True)


def rows(k):
    sym = dict(V, **CTRL, **STOPV)[k][0]; p = H / 'native' / f'nw-{sym}-{k}-all' / 'trades.json.gz'
    if not p.exists(): return None
    out = []
    for t in json.loads(gzip.open(p).read()):
        s = 1 if t['side'] in ('Long', 'Buy') else -1
        out.append(dict(op=t['open_time'], cl=t['close_time'], r=s * (t['close_price'] - t['open_price']) / t['open_price'] * 100, usd=t['net_profit'], swap=t['swap'], wd=datetime.fromisoformat(t['open_time']).weekday()))
    return sorted(out, key=lambda x: x['op'])


def stats(L, a, b):
    L = [x for x in L if a <= x['op'][:10] < b]; n = len(L)
    months = max((datetime.fromisoformat(b) - datetime.fromisoformat(a)).days / 30.437, 1e-9); days = months * 30.437 * 5 / 7
    if not n: return dict(n=0)
    w = sum(x['r'] for x in L if x['r'] > 0); l = -sum(x['r'] for x in L if x['r'] < 0); eq = pk = dd = 0.0
    for x in L: eq += x['r']; pk = max(pk, eq); dd = max(dd, pk - eq)
    return dict(n=n, per_month=round(n / months, 2), per_day=round(n / days, 3), win=round(100 * sum(x['r'] > 0 for x in L) / n, 1), R=round(sum(x['r'] for x in L), 2), pf=round(w / l, 2) if l else None,
                avgR=round(sum(x['r'] for x in L) / n, 4), ddR=round(dd, 2), usd=round(sum(x['usd'] for x in L)), swap=round(sum(x['swap'] for x in L)))


def report():
    out = {}
    for k in dict(V, **CTRL, **STOPV):
        L = rows(k)
        if L is None: continue
        out[k] = dict(windows={w: stats(L, *ab) for w, ab in WINDOWS.items()}, years={y: stats(L, f'{y}-01-01', f'{int(y) + 1}-01-01' if y != '2026' else END) for y in YEARS},
                      weekdays={d: sum(1 for x in L if x['wd'] == i) for i, d in enumerate('Mon Tue Wed Thu Fri Sat Sun'.split())})
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for k, v in out.items():
        a = v['windows']['all']; print(k, a, '| dev', v['windows']['dev'].get('R'), 'val', v['windows']['val'].get('R'), 'oos', v['windows']['oos'].get('R'), '12m', v['windows']['last12m'].get('R'), '| years', {y: s.get('R') for y, s in v['years'].items()}, '| wd', v['weekdays'])


if __name__ == '__main__': {'ea': ea, 'native': native, 'report': report}[sys.argv[1]]()
