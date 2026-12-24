"""ETH 30-day trend raw test. python study.py ea | native <variants> | report"""
import gzip, importlib.util, json, os, shutil, sys, collections, datetime
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent
sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline')); import robustness as R, data_split
SRC = H / 'EA/BTC TSM VolTarget Research EA.mq5'; EX5 = SRC.with_suffix('.ex5'); SYM = 'ETHUSD'; START, END = '2020-01-01', '2026-12-19'; DEP = 10000
BASE = dict(InpLookbackDays='30', InpVolTarget='false', InpMaxLeverage='1.0', InpRebalanceBand='100')
V = {'MAIN': dict(BASE, InpMode='1'), 'LF': dict(BASE, InpMode='0'), 'BH': dict(BASE, InpMode='2'), 'RND1': dict(BASE, InpMode='4', InpSeed='1', InpFlipProb='0.05'), 'RND2': dict(BASE, InpMode='4', InpSeed='2', InpFlipProb='0.05')}
def harness():
    s = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b
def ea():
    import subprocess, time
    ed = harness().TESTER / 'MetaEditor64.exe'; log = SRC.with_suffix('.compile.log'); t = time.time()
    subprocess.run(f'"{ed}" /portable /compile:"{SRC}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    r = log.read_bytes(); txt = r.decode('utf-16' if r[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig'); print(txt[-200:]); assert '0 errors' in txt and EX5.stat().st_mtime >= t - 2; print('COMPILED')
def native():
    b = harness(); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxETHTSM'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'eth_tsm.ex5')
    for k in sys.argv[2].split(','):
        b.CONFIG.update(model=1, end_date=END.replace('-', '.'), periods={'all': START.replace('-', '.')}, deposit=DEP, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=10800, period='H1', expert_dir='CalyxETHTSM', expert_file='eth_tsm.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': V[k]}})
        for a in range(3):
            try: b.run_case(SYM, k, 'all'); break
            except SystemExit: print('RETRY', k, flush=True)
        print('DONE', k, flush=True)
def ep(s): return datetime.datetime.fromisoformat(s[:19]).replace(tzinfo=datetime.timezone.utc).timestamp()
def rows_of(k):
    T = sorted(json.loads(gzip.open(H / f'native/nw-{SYM}-{k}-all/trades.json.gz').read()), key=lambda t: t['close_time']); bal = DEP; out = []
    for t in T:
        out.append(dict(o=t['open_time'], c=t['close_time'], net=t['net_profit'], r=t['net_profit'] / (0.01 * bal), side=t['side'], swap=t.get('swap', 0), comm=t.get('commission', 0), cost=abs(t['total_costs']) / (0.01 * bal)))
        bal += t['net_profit']
    return out
def stats(rows, a, b):
    rr = [x for x in rows if ep(a) <= ep(x['c']) < ep(b)]; r = [x['r'] for x in rr]; n = len(r); m = (ep(b) - ep(a)) / 86400 / 30.4375
    gw = sum(v for v in r if v > 0); gl = -sum(v for v in r if v < 0)
    return dict(trades=n, per_month=round(n / m, 2), per_day=round(n / (m * 30.44), 3), total_r=round(sum(r), 1), pf=round(gw / gl, 2) if gl else None, win=round(100 * sum(v > 0 for v in r) / n, 1) if n else None,
                closed_dd_r=round(R.max_drawdown(r), 1), net_usd=round(sum(x['net'] for x in rr), 0), swap_usd=round(sum(x['swap'] for x in rr), 0))
def report():
    sp = data_split.research_split(START, END); W = dict(all=(START, END), dev=(START, sp['development']['end_exclusive']), val=(sp['validation']['start'], sp['validation']['end_exclusive']),
                                                          oos=(sp['oos']['start'], END), last12m=('2025-12-19', END), last6m=('2026-06-19', END))
    out = {}
    for k in V:
        p = H / f'native/nw-{SYM}-{k}-all/trades.json.gz'
        if not p.exists(): continue
        rows = rows_of(k); wd = collections.Counter(datetime.date.fromisoformat(x['o'][:10]).weekday() for x in rows)
        out[k] = dict(windows={w: stats(rows, *v) for w, v in W.items()}, years={y: stats(rows, f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else END)['total_r'] for y in range(2020, 2027)},
                      longs=round(sum(x['r'] for x in rows if x['side'] == 'Long'), 1), shorts=round(sum(x['r'] for x in rows if x['side'] == 'Short'), 1), weekday_opens=dict(sorted(wd.items())),
                      return_pct=round(sum(x['net'] for x in rows) / DEP * 100, 1))
        if k == 'MAIN': out[k]['mc'] = (lambda t: dict(resample=t['resample']['red_pct'], randomize=t['randomize']['both']['red_pct']))(R.three_monte_carlo([x['r'] for x in rows], runs=1000))
        print(k, json.dumps({x: out[k][x] for x in out[k] if x != 'windows'}), '\n  ', {w: out[k]['windows'][w] for w in out[k]['windows']})
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1))
if __name__ == '__main__': globals()[sys.argv[1]]()
