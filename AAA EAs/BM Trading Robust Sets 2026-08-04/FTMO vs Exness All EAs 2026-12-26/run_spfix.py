"""USDJPY EAs on USDJPY.ftm5 (FTMO prices, Jan-Sep 2021 spread repaired, FTMO swaps) vs USDJPY.ftm2 (as before, FTMO swaps). Same harness / package EX5 + inputs as run_ab.py B.
-> native-spfix/<key>-ftm5 and <key>-ftm2 (London + Gotobi ftm2 controls = native-swap/<key>, reused). uv run python "<this>" """
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('r0', H / 'run.py'); R0 = importlib.util.module_from_spec(s); s.loader.exec_module(R0)
os.environ['RUNMOD'] = ''
s = importlib.util.spec_from_file_location('r2', H / 'run2.py'); R2 = importlib.util.module_from_spec(s); s.loader.exec_module(R2)
E = [e for e in R0.entries() if e['canonical'] == 'USDJPY'] + [e for e in R2.entries() if e['key'] in ('usdjpy-breakout-nyc', 'usdjpy-breakout-daily')]
NI = R0.NI; NI.H = H; b = NI.harness(); out = H / 'native-spfix'; b.OUT = out; b.STATUS = out / 'status.json'; out.mkdir(exist_ok=True)
assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxFTMOAll'; dest.mkdir(parents=True, exist_ok=True)
jobs = [(e, 'USDJPY.ftm5', e['key'] + '-ftm5') for e in E] + [(e, 'USDJPY.ftm2', e['key'] + '-ftm2') for e in E if e['key'] in ('usdjpy-breakout-nyc', 'usdjpy-breakout-daily')]
for e, sym, name in jobs:
    final = out / name
    if (final / 'trades.json.gz').exists(): continue
    fn = e['key'] + '.ex5'; shutil.copy2(R0.P / e['pkg'] / e['expert'], dest / fn)
    inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    b.CONFIG.update(model=1, end_date=R0.END.replace('-', '.'), periods={'p': '2020.01.01'}, deposit=100000, currency='USD', execution_delay_ms=150,
                    profile='Calyx Research Empty', timeout_seconds=21600, period=R0.TF[int(e['period'])], expert_dir='CalyxFTMOAll', expert_file=fn, controls={},
                    common_inputs={}, variants={name: {'label': name, 'inputs': {k: str(v) for k, v in inp.items()}}})
    try: b.run_case(sym, name, 'p')
    except SystemExit as x: print('run_case exit', x, flush=True)
    sdir = out / f'nw-{sym}-{name}-p'
    if sdir.exists(): shutil.move(str(sdir), str(final))
    print('DONE', name, flush=True)
print('RUN DONE', flush=True)
