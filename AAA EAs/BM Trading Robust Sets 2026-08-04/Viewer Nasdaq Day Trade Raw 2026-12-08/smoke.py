"""Smoke run (not a result): USTEC MAIN 2026-09-28 -> 11-28, checks entries / trail / 15:55 flat before the main runs."""
import importlib.util, shutil, sys
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py'); st = importlib.util.module_from_spec(s); s.loader.exec_module(st)
b = st.harness(); b.OUT = H / 'native-smoke'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
dest = b.TESTER / 'MQL5/Experts/CalyxViewerNdq'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(st.EX5, dest / 'viewerndq.ex5')
b.CONFIG.update(model=4, end_date='2026.11.28', periods={'sm': '2026.09.28'}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                timeout_seconds=3600, period='M5', expert_dir='CalyxViewerNdq', expert_file='viewerndq.ex5', controls={}, common_inputs={}, variants={'MAIN': {'label': 'MAIN', 'inputs': {}}})
b.run_case('USTEC', 'MAIN', 'sm')
