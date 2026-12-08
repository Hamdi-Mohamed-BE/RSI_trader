"""Native parity for BEST1STEP-20261208B Nasdaq Efficiency Breakout (no-guard package). Model 4 (Exness real ticks), 150 ms, $10k, Exness USTEC M5, 2026-01-02 -> 2026-11-28.
RAW    = Viewer Nasdaq Day Trade Raw 2026-12-08 research EX5 (v1.00) with the EXIT inputs (InpTrail=false, 0.5% of balance, rounded UP) -> reference.
NEW    = Packages/Best1Step wrapper (live broker clock / restart check / RiskSupport budget InpPortfolioPercent 0.5, InpRiskPercent 0.5 calibration, CNO OFF, news OFF) -> must equal RAW.
NEWSON = NEW with InpCalyxNewsBlock=true and no Calyx News Guard running -> must equal NEW. python parity_gotobi.py run | report"""
import gzip, importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; L = H.parents[1]; B = L.parent; PKG = L / 'Packages/Best1Step'; RAW_EX5 = B / 'Viewer Nasdaq Day Trade Raw 2026-12-08/EA/Viewer Nasdaq Day Trade Research EA.ex5'
START, END = '2026-01-02', '2026-11-28'


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def entry(): return next(e for e in json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries'] if e['key'] == 'nasdaq-efficiency-breakout')


def cases():
    yield 'RAW', 'neb-raw.ex5', dict(InpTrail='false', InpRiskPercent='0.5', InpServerUtcOffsetHours='0')
    new = dict(entry()['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    yield 'NEW', 'neb-b1.ex5', new
    yield 'NEWSON', 'neb-b1.ex5', dict(new, InpCalyxNewsBlock='true')


def run():
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxB11Parity'; dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(PKG / entry()['expert'], dest / 'neb-b1.ex5'); shutil.copy2(RAW_EX5, dest / 'neb-raw.ex5')
    for tag, ex5, inp in cases():
        name = f'neb-{tag}'; final = H / 'native' / f'nw-{name}'
        if (final / 'trades.json.gz').exists(): continue
        b.CONFIG.update(model=4, end_date=END.replace('-', '.'), periods={'p': START.replace('-', '.')}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=10800, period='M5', expert_dir='CalyxB11Parity', expert_file=ex5, controls={}, common_inputs={}, variants={name: {'label': name, 'inputs': inp}})
        try: b.run_case('USTEC', name, 'p')
        except SystemExit as x: print('run_case exit', x)
        src = H / 'native' / f'nw-USTEC-{name}-p'
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', name, flush=True)


def key(t): return (t['open_time'][:19], t['side'], round(t['volume'], 4), t['close_time'][:19], round(t['net_profit'], 2))


def load(tag):
    p = H / 'native' / f'nw-neb-{tag}' / 'trades.json.gz'
    return [key(t) for t in sorted(json.loads(gzip.open(p).read()), key=lambda t: (t['open_time'], t['close_time']))] if p.exists() else None


def report():
    T = {tag: load(tag) for tag, _, _ in cases()}
    out = {k: (dict(trades=len(v), net=round(sum(x[4] for x in v), 2)) if v is not None else None) for k, v in T.items()}
    out['NEW == RAW'] = T['NEW'] is not None and T['NEW'] == T['RAW']; out['NEWSON == NEW'] = T['NEWSON'] is not None and T['NEWSON'] == T['NEW']
    if T['NEW'] and T['RAW'] and T['NEW'] != T['RAW']: out['first_diff'] = next((i for i, (x, y) in enumerate(zip(T['NEW'], T['RAW'])) if x != y), None)
    (H / 'PARITY_NEB.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    {'run': run, 'report': report}[sys.argv[1]]()
