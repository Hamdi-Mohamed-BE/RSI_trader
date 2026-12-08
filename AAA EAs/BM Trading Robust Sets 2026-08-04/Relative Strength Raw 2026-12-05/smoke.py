"""Smoke run: MAIN on 2026-10-01 -> 2026-11-28 (not part of the evidence)."""
import importlib.util, shutil, sys
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py'); st = importlib.util.module_from_spec(s); s.loader.exec_module(st)
b = st.harness(); b.OUT = H / 'native-smoke'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
dest = b.TESTER / 'MQL5/Experts/CalyxRelStrength'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(st.EX5, dest / 'relstrength.ex5')
b.CONFIG.update(model=4, end_date='2026.11.28', periods={'smoke': '2026.10.01'}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                timeout_seconds=3600, period='M1', expert_dir='CalyxRelStrength', expert_file='relstrength.ex5', controls={}, common_inputs={}, variants={'MAIN': {'label': 'MAIN', 'inputs': {}}})
print(b.run_case('USTEC', 'MAIN', 'smoke')['metrics'])
