"""Native MT5 runs (Model 1 = M1 OHLC on USTEC.dkm1: Dukascopy M1 bid bars + per-bar spread, Exness USTEC specs, 24 h sessions; the Exness USTEC table
this week treats every Friday as closed and Thursday 21:00 UTC as closed - see native/nw-USTEC-FRI_CHECK-all). of the NQ box EA (isolated tester, Exness USTEC). Run from AAA EAs/EA store: uv run python "<this>" ea | native [variants] | report"""
import gzip, importlib.util, json, os, shutil, sys, time
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PACKAGE = H.parent
SRC = H / 'EA/NQ Box Research EA.mq5'; EX5 = SRC.with_suffix('.ex5'); SYM = 'USTEC.dkm1'; DEP = 10000; NAT = 'native-dkm1'
START, END = '2020-01-01', '2026-12-19'
dot = lambda s: s.replace('-', '.')  # noqa: E731
V = {'RAW_A': {}, 'RAW_B': {'InpTrend15': 'true'},
     'A1': {'InpBoxStartMin': '555', 'InpLastSignalMin': '720', 'InpTargetR': '6', 'InpBreakeven': 'true', 'InpDailyTrend': 'true'},
     'B2': {'InpBoxStartMin': '510', 'InpLastSignalMin': '600', 'InpStopMode': '1', 'InpTargetR': '6', 'InpDirection': '1', 'InpTrend15': 'true'},
     'FRI_CHECK': {}}
tt = importlib.util.spec_from_file_location('tt', PACKAGE / 'DE40 Turnaround Tuesday Raw 2026-12-21/study.py'); TT = importlib.util.module_from_spec(tt); tt.loader.exec_module(TT)
_TH = TT.harness


def harness():
    TT.H = H; TT.NAT = NAT; return _TH()


def ea():
    TT.SRC = SRC; TT.EX5 = EX5; TT.harness = harness; TT.ea()


def native():
    b = harness(); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxNQBox'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'nqbox.ex5')
    for k in sys.argv[2].split(','):
        st = '2026-11-01' if k == 'FRI_CHECK' else START
        b.CONFIG.update(model=1, end_date=dot(END), periods={'all': dot(st)}, deposit=DEP, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=21600, period='M1', expert_dir='CalyxNQBox', expert_file='nqbox.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': V[k]}})
        for attempt in range(3):
            try: b.run_case(SYM, k, 'all'); break
            except SystemExit: print('RETRY', k, flush=True); time.sleep(60)
        print('DONE', k, flush=True)


if __name__ == '__main__': {'ea': ea, 'native': native}[sys.argv[1]]()
