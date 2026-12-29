"""Live Profile 10K (owner 2026-12-29: "best profile for a 10k real account, 1-3% per trade ... use exness"). Every EA we have in a live package (first package that has the
key: Best1Step, Steady12, Aggressive, ProfileA, ProfileB, BestPlus16), package EX5 + inputs UNCHANGED (Nasdaq 5M DI ON as installed), each EA alone, native Model 1,
$100k, 0.5% of balance, 150 ms, EXNESS prices only: USTEC.exm1 / XAUUSD.exm1 / USDJPY.exm1 / DE30.exm1 (24 h broker M1 copies), BTCUSD / UK100 / ETHUSD broker symbols,
2020-01-01 -> 2026-12-19 excl. (last Exness M1 export). Run from AAA EAs/EA store: uv run python "<this>" run [key ...]"""
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; P = B / '_00 Live profiles/Packages'
START, END = '2020-01-01', '2026-12-19'; TF = {1: 'M1', 5: 'M5', 10: 'M10', 15: 'M15', 30: 'M30', 60: 'H1', 240: 'H4'}
FEED = {'USTEC': 'USTEC.exm1', 'XAUUSD': 'XAUUSD.exm1', 'USDJPY': 'USDJPY.exm1', 'BTCUSD': 'BTCUSD', 'UK100': 'UK100', 'DE30': 'DE30.exm1', 'ETHUSD': 'ETHUSD'}
PKGS = ('Best1Step', 'Steady12', 'Aggressive', 'ProfileA', 'ProfileB', 'BestPlus16')
spec = importlib.util.spec_from_file_location('ni', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); NI = importlib.util.module_from_spec(spec); spec.loader.exec_module(NI)


def entries():
    out = []; seen = set()
    for pk in PKGS:
        for e in json.loads((P / pk / 'Package.json').read_text(encoding='utf-8-sig'))['entries']:
            if e['key'] not in seen: seen.add(e['key']); out.append(dict(e, pkg=pk))
    return out


def run(only):
    NI.H = H; b = NI.harness(); b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxLive10K'; dest.mkdir(parents=True, exist_ok=True)
    for e in entries():
        if only and e['key'] not in only: continue
        sym = FEED[e['canonical']]; name = e['key']; final = H / 'native' / name
        if (final / 'trades.json.gz').exists(): continue
        fn = e['key'] + '.ex5'; shutil.copy2(P / e['pkg'] / e['expert'], dest / fn)
        inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        if e['key'] == 'nasdaq-5m-candle-momentum': inp['InpRequireDIAgreement'] = 'true'
        if 'InpRefSymbol' in inp: inp['InpRefSymbol'] = 'US500.exm1'
        b.CONFIG.update(model=1, end_date=END.replace('-', '.'), periods={'p': START.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150,
                        profile='Calyx Research Empty', timeout_seconds=21600, period=TF[int(e['period'])], expert_dir='CalyxLive10K', expert_file=fn, controls={},
                        common_inputs={}, variants={name: {'label': name, 'inputs': {k: str(v) for k, v in inp.items()}}})
        try: b.run_case(sym, name, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        s = H / 'native' / f'nw-{sym}-{name}-p'
        if s.exists(): shutil.move(str(s), str(final))
        print('DONE', name, e['pkg'], sym, flush=True)
    print('RUN DONE', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'list':
        for e in entries(): print(e['key'], e['pkg'], e['canonical'], e['period'], e['expert'])
    elif sys.argv[1] == 'run': run(sys.argv[2:])
