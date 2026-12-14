"""Native MT5 check of the FOMC Gold Presser EA vs the XAU News Rebuild S4 ledger (Dukascopy Python replay).
Exness XAUUSD M1, Model 4 (real ticks from 2026-01, generated before), 150 ms, $10k, 0.5%. python native.py run | report"""
import gzip, importlib.util, json, os, shutil, sys
from datetime import datetime, timezone
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; EX5 = H / 'EA/FOMC Gold Presser EA.ex5'
START, END = '2021-01-01', '2026-12-13'


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def run():
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxFomc'; dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(EX5, dest / 'fomc.ex5'); name = 'fomc-main'
    b.CONFIG.update(model=4, end_date=END.replace('-', '.'), periods={'p': START.replace('-', '.')}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                    timeout_seconds=10800, period='M1', expert_dir='CalyxFomc', expert_file='fomc.ex5', controls={}, common_inputs={},
                    variants={name: {'label': name, 'inputs': dict(InpRiskPercent='0.5', InpServerUtcOffsetHours='0')}})
    try: b.run_case('XAUUSD', name, 'p')
    except SystemExit as x: print('run_case exit', x)
    print('DONE', flush=True)


def report():
    T = sorted(json.loads(gzip.open(H / 'native/nw-XAUUSD-fomc-main-p/trades.json.gz').read()), key=lambda t: t['open_time'])
    P = {x['id'][5:]: x for x in json.loads((B / 'XAU News Rebuild Raw 2026-12-09/ledgers/S4.json').read_text()) if x['id'] >= 'FOMC_2021'}
    rows = []; same = 0; both = 0
    for t in T:
        d = t['open_time'][:10].replace('-', ''); side = 1 if t['side'] == 'Long' else -1; p = P.get(d)
        risk_usd = 50.0   # nominal: 0.5% of the ~$10k start; R shown from the money result / planned risk of the trade
        rows.append(dict(day=d, side=side, open=t['open_time'], close=t['close_time'], net=t['net_profit'], py_side=p['side'] if p else None, py_r=round(p['r'], 2) if p else None))
        if p: both += 1; same += p['side'] == side
    only_py = sorted(set(P) - {r['day'] for r in rows})
    out = dict(native_trades=len(T), python_trades_same_period=len(P), matched_days=both, same_side=same, only_python=only_py,
               only_native=[r['day'] for r in rows if r['py_side'] is None], native_net=round(sum(t['net_profit'] for t in T), 2),
               native_pf=round(sum(t['net_profit'] for t in T if t['net_profit'] > 0) / -sum(t['net_profit'] for t in T if t['net_profit'] < 0), 2), rows=rows)
    (H / 'NATIVE.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    {'run': run, 'report': report}[sys.argv[1]]()
