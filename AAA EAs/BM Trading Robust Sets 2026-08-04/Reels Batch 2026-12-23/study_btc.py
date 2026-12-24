"""Reel DhOGpOGRZ13 (Pattern Exit): BTC buy 21:00 UTC, sell 23:00 UTC daily, no stop. Native MT5 (isolated tester), Exness BTCUSD, $10k notional, 1R = 1% of price ($100).
Run from AAA EAs/EA store: uv run python "<this>" ea | native [variants] | report"""
import gzip, importlib.util, json, os, shutil, subprocess, sys, time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PACKAGE = H.parent
SRC = H / 'EA/Hour Hold Research EA.mq5'; EX5 = SRC.with_suffix('.ex5'); SYM = 'BTCUSD'; DEP = 10000
START, END = '2020-01-01', '2026-12-19'; NAT = 'native-btc'
dot = lambda s: s.replace('-', '.')  # noqa: E731
V = {'BTC_MAIN': {}, 'BTC_CTRL_13': {'InpBuyHour': '13', 'InpSellHour': '15'}, 'BTC_CTRL_03': {'InpBuyHour': '3', 'InpSellHour': '5'}, 'BTC_WEEKDAYS': {'InpWeekdaysOnly': 'true'}}
tt = importlib.util.spec_from_file_location('tt', PACKAGE / 'DE40 Turnaround Tuesday Raw 2026-12-21/study.py'); TT = importlib.util.module_from_spec(tt); tt.loader.exec_module(TT)


_TH = TT.harness


def harness():
    TT.H = H; TT.NAT = NAT; return _TH()


def ea():
    TT.SRC = SRC; TT.EX5 = EX5; TT.harness = harness; TT.ea()


def native():
    b = harness(); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxReels'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'hh.ex5')
    for k in (sys.argv[2].split(',') if len(sys.argv) > 2 else list(V)):
        b.CONFIG.update(model=1, end_date=dot(END), periods={'all': dot(START)}, deposit=DEP, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=21600, period='M1', expert_dir='CalyxReels', expert_file='hh.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': V[k]}})
        for attempt in range(3):
            try: b.run_case(SYM, k, 'all'); break
            except SystemExit: print('RETRY', k, flush=True); time.sleep(60)
        print('DONE', k, flush=True)


if __name__ == '__main__': {'ea': ea, 'native': native}[sys.argv[1]]()
