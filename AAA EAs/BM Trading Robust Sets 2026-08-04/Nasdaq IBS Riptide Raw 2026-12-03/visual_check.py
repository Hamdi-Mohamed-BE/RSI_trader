"""Smoke test of the shared harness in visual mode (owner 2026-12-03): MAIN, one month, case VISUALCHECK. Not part of the study results."""
import importlib.util, sys, time
from pathlib import Path
H = Path(__file__).resolve().parent; s = importlib.util.spec_from_file_location('st', H / 'study.py'); st = importlib.util.module_from_spec(s); s.loader.exec_module(st)
b = st.harness(); assert b.visual_mode()
b.CONFIG.update(model=4, end_date='2026.11.28', periods={'1m': '2026.10.28'}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                timeout_seconds=1800, period='M5', expert_dir='CalyxRiptide', expert_file='riptide.ex5', controls={}, common_inputs={}, variants={'VISUALCHECK': {'label': 'v', 'inputs': {}}})
t = time.time(); m = b.run_case('USTEC', 'VISUALCHECK', '1m'); print('SECONDS', round(time.time() - t), (H / 'native/nw-USTEC-VISUALCHECK-1m/tester.ini').read_text(encoding='utf-8-sig').count('Visual=1'))
