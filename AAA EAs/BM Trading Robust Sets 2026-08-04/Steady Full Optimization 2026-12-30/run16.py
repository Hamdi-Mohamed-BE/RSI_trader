"""Best Plus 16 addendum (owner 2026-12-30 'do same for the best 16 profile EAs'): native single-EA runs (PLAN.md): Packages/Steady12 EX5 + inputs UNCHANGED (Nasdaq 5M DI ON as installed), native Model 1, $100k, 0.5%,
150 ms. Feeds: USTEC -> US100.h20 (Dukascopy to 2021-09-20, FTMO after), XAUUSD -> XAUUSD.ftm2 + a 2021 run on XAUUSD.d21 (Dukascopy; FTMO gold Jan-Sep 2021 faulty),
USDJPY -> USDJPY.ftm2, BTCUSD -> BTCUSD.ftm2. Window 2020-01-01 -> 2026-12-19 excl. Run from AAA EAs/EA store: uv run python "<this>" run [key ...]"""
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; P = B / '_00 Live profiles/Packages/BestPlus16'
END = '2026-12-19'; TF = {1: 'M1', 5: 'M5', 10: 'M10', 15: 'M15', 30: 'M30', 60: 'H1', 240: 'H4'}
FEED = {'USTEC': 'US100.h20', 'XAUUSD': 'XAUUSD.ftm2', 'USDJPY': 'USDJPY.ftm2', 'BTCUSD': 'BTCUSD.ftm2'}
spec = importlib.util.spec_from_file_location('ni', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); NI = importlib.util.module_from_spec(spec); spec.loader.exec_module(NI)


def entries(): return [e for e in json.loads((P / 'Package.json').read_text(encoding='utf-8-sig'))['entries'] if e['key'] in ('ema3', 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily')]


def jobs():
    for e in entries():
        yield e, FEED[e['canonical']], e['key'], '2020-01-01', END
        if e['canonical'] == 'XAUUSD': yield e, 'XAUUSD.d21', e['key'] + '-D21', '2021-01-04', '2021-10-01'


def run(only):
    NI.H = H; b = NI.harness(); b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxSteadyOpt'; dest.mkdir(parents=True, exist_ok=True)
    for e, sym, name, d0, d1 in jobs():
        if only and e['key'] not in only: continue
        final = H / 'native' / name
        if (final / 'trades.json.gz').exists(): continue
        fn = e['key'] + '.ex5'; shutil.copy2(P / e['expert'], dest / fn)
        inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        if e['key'] == 'nasdaq-5m-candle-momentum': inp['InpRequireDIAgreement'] = 'true'
        b.CONFIG.update(model=1, end_date=d1.replace('-', '.'), periods={'p': d0.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150,
                        profile='Calyx Research Empty', timeout_seconds=21600, period=TF[int(e['period'])], expert_dir='CalyxSteadyOpt', expert_file=fn, controls={},
                        common_inputs={}, variants={name: {'label': name, 'inputs': {k: str(v) for k, v in inp.items()}}})
        try: b.run_case(sym, name, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        s = H / 'native' / f'nw-{sym}-{name}-p'
        if s.exists(): shutil.move(str(s), str(final))
        print('DONE', name, flush=True)
    print('RUN DONE', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2:])
