"""Owner 2026-12-30: "use 2020-2022 as out of sample too" (with 2017-2020): Best Plus 16 (18 charts) on the years BEFORE its roster / risk selection (2022-2026).
Native single-EA MT5 runs of the Best Plus 16 package EX5 + inputs (Packages/BestPlus16/Package.json, UNCHANGED; Nasdaq 5M DI ON as installed), Model 1, $100k, 0.5%, 150 ms,
24 h custom symbols (same method as FTMO Out Of Sample 2018-2019 2026-12-27/run_1720.py):
  window A 2017-01-02 -> 2021-01-01, feed O17: XAUUSD.o17 / USDJPY.o17 / BTCUSD.o17 (FTMO-Server2 prices, FTMO swaps) + US100.o17 (Dukascopy, FTMO has no US100 then).
           All 18 run (the 11 Steady EAs' earlier native1720 runs do not record the EX5 hash).
  window B 2021-01-04 -> 2022-01-03 (all 18): US100.h20 (Dukascopy until 2021-09-20, FTMO after), XAUUSD.d21 (Dukascopy gold: FTMO gold Jan-Sep 2021 is bad),
           USDJPY.ftm5 (FTMO prices, 2021 spread repaired), BTCUSD.ftm2 (FTMO).
  Relative Strength reference = US500.exm1 (Exness: no FTMO / Dukascopy US500 on these dates) -> its window-A trades start when US500.exm1 history starts.
Run from AAA EAs/EA store: uv run python "<this>" run A|B [key ...]"""
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = next(p for p in H.parents if p.name == 'BM Trading Robust Sets 2026-08-04'); P = B / '_00 Live profiles/Packages' / os.environ.get('PKG', 'BestPlus16')   # PKG=Steady12 for the 3 Steady-only EAs (Selective V3, XAU RSI VWAP, ORB VP VC)
TF = {1: 'M1', 5: 'M5', 10: 'M10', 15: 'M15', 30: 'M30', 60: 'H1', 240: 'H4'}
WIN = {'A': ('2017-01-02', '2021-01-01', {'USTEC': 'US100.o17', 'XAUUSD': 'XAUUSD.o17', 'USDJPY': 'USDJPY.o17', 'BTCUSD': 'BTCUSD.o17'}),
       'B': ('2021-01-04', '2022-01-03', {'USTEC': 'US100.h20', 'XAUUSD': 'XAUUSD.d21', 'USDJPY': 'USDJPY.ftm5', 'BTCUSD': 'BTCUSD.ftm2'})}
DONE_A = set()   # all 18 rerun in window A too (earlier runs ~1 min each and do not record the EX5 hash; one consistent package build)
def find(n):
    for b in (B / 'studies', B):
        if (b / n).exists(): return b / n
spec = importlib.util.spec_from_file_location('ni', find('Nasdaq EAs On Other Indices 2026-12-23') / 'run.py'); NI = importlib.util.module_from_spec(spec); spec.loader.exec_module(NI)


def run(win, only):
    a, z, feed = WIN[win]; out = H / f'native{win}'
    NI.H = H; b = NI.harness(); b.OUT = out; b.STATUS = out / 'status.json'; out.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxBP16OOS'; dest.mkdir(parents=True, exist_ok=True)
    pkg = json.loads((P / 'Package.json').read_text(encoding='utf-8-sig'))
    for e in pkg['entries']:
        if (only and e['key'] not in only) or (win == 'A' and e['key'] in DONE_A): continue
        sym = feed[e['canonical']]; name = f"{e['key']}-{win}{os.environ.get('SUFFIX', '')}"; final = out / name   # SUFFIX=-STD for the Steady12 package runs (NQ B2 / BTC EX5 bytes differ: separate compile)
        if (final / 'trades.json.gz').exists(): continue
        fn = e['key'] + '.ex5'; shutil.copy2(P / e['expert'], dest / fn)
        inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        if e['key'] == 'nasdaq-5m-candle-momentum': inp['InpRequireDIAgreement'] = 'true'
        if e['key'] == 'relative-strength': inp['InpRefSymbol'] = 'US500.exm1'
        b.CONFIG.update(model=1, end_date=z.replace('-', '.'), periods={'p': a.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150,
                        profile='Calyx Research Empty', timeout_seconds=21600, period=TF[int(e['period'])], expert_dir='CalyxBP16OOS', expert_file=fn, controls={},
                        common_inputs={}, variants={name: {'label': name, 'inputs': {k: str(v) for k, v in inp.items()}}})
        try: b.run_case(sym, name, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        s = out / f'nw-{sym}-{name}-p'
        if s.exists(): shutil.move(str(s), str(final))
        print('DONE', name, flush=True)
    print('RUN DONE', win, flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2], sys.argv[3:])
