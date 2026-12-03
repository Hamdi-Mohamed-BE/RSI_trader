"""Smoke: each free BM Trading EA with its DEFAULT inputs, XAUUSD M15, 2026-10-01 -> 2026-11-01, Model 1, to read the exact input names from the report. Not a result."""
import gzip, importlib.util, json, os, re, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('nw', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
b.ROOT = H; b.OUT = H / 'smoke'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
assert not b.isolated_running()
for ea in ('Go Long EA', 'Turnaround Tuesday EA', 'Ninja Turtle Scalper EA', 'The Fisherman EA', 'ATR Candle Breakout EA'):
    key = ea.replace(' ', '')
    b.CONFIG.update(model=1, end_date='2026.11.01', periods={'s': '2026.10.01'}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                    timeout_seconds=1800, period='M15', expert_dir='BMFree', expert_file=f'{ea}.ex5', controls={}, common_inputs={}, variants={key: {'label': key, 'inputs': {}}})
    try: b.run_case('XAUUSD', key, 's')
    except SystemExit as x: print('exit', x)
    print('DONE', ea, flush=True)
