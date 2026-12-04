"""Native parity for BEST1STEP-20261203 Gold Breakout QL (no-guard package). Model 4, 150 ms, $100k, XAUUSD M30, 2023-11-28 -> 2026-11-28 (same window as
Gold Breakout QL Optimization 2026-12-03/native/nw-XAUUSD-V120-3y = v1.20 PICK, identical to the tested v1.10 PICK ledger).
NEW = Packages/Best1Step wrapper (RiskSupport budget InpPortfolioPercent 1.0, InpRiskPercent 0.5 calibration, CNO OFF, news OFF) -> must be identical.
NEWSON = NEW with InpCalyxNewsBlock=true and no Calyx News Guard running -> must equal NEW. python parity_gbql.py run | report"""
import gzip, importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; L = H.parents[1]; B = L.parent; PKG = L / 'Packages/Best1Step'; REF = B / 'Gold Breakout QL Optimization 2026-12-03/native/nw-XAUUSD-V121M2-3y/trades.json.gz'   # 2026-12-04: v1.21 InpSameLevel 2 (v1.20 results: native-v120/, PARITY_GBQL_v120.json)
START, END = '2023-11-28', '2026-11-28'


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def entry(): return next(e for e in json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries'] if e['key'] == 'gold-breakout-ql')


def cases():
    e = entry(); new = dict(e['inputs'], InpPortfolioPercent='1.0', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    yield 'NEW', new
    yield 'NEWSON', dict(new, InpCalyxNewsBlock='true')


def run():
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxB11Parity'; dest.mkdir(parents=True, exist_ok=True)
    e = entry(); shutil.copy2(PKG / e['expert'], dest / 'gbql-b1.ex5')
    for tag, inp in cases():
        name = f'gold-breakout-ql-{tag}'; final = H / 'native' / f'nw-{name}'
        if (final / 'trades.json.gz').exists(): continue
        b.CONFIG.update(model=4, end_date=END.replace('-', '.'), periods={'p': START.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=7200, period='M30', expert_dir='CalyxB11Parity', expert_file='gbql-b1.ex5', controls={}, common_inputs={}, variants={name: {'label': name, 'inputs': inp}})
        try: b.run_case('XAUUSD', name, 'p')
        except SystemExit as x: print('run_case exit', x)
        src = H / 'native' / f'nw-XAUUSD-{name}-p'
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', name, flush=True)


def key(t): return (t['open_time'][:19], t['side'], round(t['volume'], 4), t['close_time'][:19], round(t['net_profit'], 2))


def load(p): return [key(t) for t in sorted(json.loads(gzip.open(p).read()), key=lambda t: (t['open_time'], t['close_time']))] if p.exists() else None


def report():
    ref = load(REF); T = {tag: load(H / 'native' / f'nw-gold-breakout-ql-{tag}' / 'trades.json.gz') for tag, _ in cases()}
    out = dict(reference_v121m2=dict(trades=len(ref), net=round(sum(x[4] for x in ref), 2)), **{k: (dict(trades=len(v), net=round(sum(x[4] for x in v), 2)) if v else None) for k, v in T.items()})
    out['NEW == v1.21 InpSameLevel 2 (V121M2-3y)'] = T['NEW'] == ref; out['NEWSON == NEW'] = T['NEWSON'] is not None and T['NEWSON'] == T['NEW']
    if T['NEW'] and T['NEW'] != ref: out['first_diff'] = next((i for i, (x, y) in enumerate(zip(T['NEW'], ref)) if x != y), None)
    (H / 'PARITY_GBQL.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    {'run': run, 'report': report}[sys.argv[1]]()
