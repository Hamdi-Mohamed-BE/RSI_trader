"""LW Breakout Optimization 2026-12-23 native confirmation (copy of YouTube Pair study.py). Run from AAA EAs/EA store: uv run python "<this>" ea | native K1,K2"""
import importlib.util, os, shutil, sys, time
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PACKAGE = H.parent
SRC = H / 'EA/LW Breakout Research EA.mq5'; EX5 = SRC.with_suffix('.ex5'); DEP = 10000; NAT = 'native'; END = '2026-12-19'
dot = lambda s: s.replace('-', '.')  # noqa: E731
V = {'LW_RAW': ('USTEC.dkm1', '2020-01-01', {'InpMode': '1'}),
     'PICK': ('USTEC.dkm1', '2020-01-01', {'InpMode': '1', 'InpLwAnchor': '1', 'InpLwStartMin': '600', 'InpLwStopMul': '0.5', 'InpLwMgmt': '1', 'InpLwNarrow': 'true'}),
     'PICK2': ('USTEC.dkm1', '2020-01-01', {'InpMode': '1', 'InpLwStartMin': '585', 'InpLwStopMul': '0.5', 'InpLwTargetMul': '1.5', 'InpLwMgmt': '1', 'InpLwNarrow': 'true'}),
     'LW_STOP': ('USTEC.dkm1', '2020-01-01', {'InpMode': '1', 'InpLwStopMul': '1.0'}),
     'F1': ('USTEC.dkm1', '2020-01-01', {'InpMode': '1', 'InpLwAnchor': '1', 'InpLwStartMin': '600', 'InpLwLastMin': '660', 'InpLwExitMin': '720', 'InpLwMgmt': '2'})}
ENDS = {'GORB_LOT01': '2026-11-21'}
tt = importlib.util.spec_from_file_location('tt', PACKAGE / 'DE40 Turnaround Tuesday Raw 2026-12-21/study.py'); TT = importlib.util.module_from_spec(tt); tt.loader.exec_module(TT)
_TH = TT.harness


def harness():
    TT.H = H; TT.NAT = NAT; return _TH()


def ea():
    TT.SRC = SRC; TT.EX5 = EX5; TT.harness = harness; TT.ea()


def native():
    b = harness(); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxLWOpt'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'lwopt.ex5')
    for k in sys.argv[2].split(','):
        sym, st, inp = V[k]
        b.CONFIG.update(model=1, end_date=dot(ENDS.get(k, END)), periods={'all': dot(st)}, deposit=DEP, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=21600, period='M1', expert_dir='CalyxLWOpt', expert_file='lwopt.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': inp}})
        for attempt in range(3):
            try: b.run_case(sym, k, 'all'); break
            except SystemExit: print('RETRY', k, flush=True); time.sleep(60)
        print('DONE', k, flush=True)


if __name__ == '__main__': {'ea': ea, 'native': native}[sys.argv[1]]()
