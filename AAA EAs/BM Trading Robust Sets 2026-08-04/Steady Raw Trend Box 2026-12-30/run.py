"""Owner 2026-12-30: "yes run the steady sim with raw trend box". Native run of the NQ pre-market box RAW trend version (RAW_B of NQ Box Optimization 2026-12-23:
EA defaults + InpTrend15=true -> box 09:00-09:30 NY, signals to 10:30, stop other side of the box, 3R target, no BE, exit 16:00, both directions, 15m SMA50/200 trend)
with the SAME installed Steady12 wrapper EX5 as NQ Box B2 (only inputs differ), FTMO prices US100.ftm2 with FTMO real swaps, Model 1, $100k, 0.5%, 150 ms,
2021-02-01 -> 2026-12-19 = identical harness to FTMO vs Exness All EAs 2026-12-26/run_ab.py mode B. -> native-swap/nq-box-raw-tr"""
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('r0', B / 'FTMO vs Exness All EAs 2026-12-26/run.py'); R0 = importlib.util.module_from_spec(s); s.loader.exec_module(R0)
RAW = dict(InpBoxStartMin='540', InpSignalTF='5', InpLastSignalMin='630', InpStopMode='0', InpTargetR='3', InpBreakeven='false', InpExitMin='960', InpDirection='0',
           InpTrend15='true', InpDailyTrend='false')
if __name__ == '__main__':
    e = [x for x in R0.entries() if x['key'] == 'nq-box-b2'][0]; NI = R0.NI; NI.H = H; b = NI.harness(); out = H / 'native-swap'; b.OUT = out; b.STATUS = out / 'status.json'
    out.mkdir(exist_ok=True); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxFTMOAll'; dest.mkdir(parents=True, exist_ok=True)
    name = 'nq-box-raw-tr'; fn = 'nq-box-b2.ex5'; shutil.copy2(R0.P / e['pkg'] / e['expert'], dest / fn)
    inp = dict(e['inputs'], **RAW, InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    b.CONFIG.update(model=1, end_date='2026.12.19', periods={'p': '2021.02.01'}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                    timeout_seconds=21600, period='M1', expert_dir='CalyxFTMOAll', expert_file=fn, controls={}, common_inputs={},
                    variants={name: {'label': name, 'inputs': {k: str(v) for k, v in inp.items()}}})
    try: b.run_case('US100.ftm2', name, 'p')
    except SystemExit as x: print('run_case exit', x, flush=True)
    sdir = out / f'nw-US100.ftm2-{name}-p'
    if sdir.exists(): shutil.move(str(sdir), str(out / name))
    print('DONE', flush=True)
