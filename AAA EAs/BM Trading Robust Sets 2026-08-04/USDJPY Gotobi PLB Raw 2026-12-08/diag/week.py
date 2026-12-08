import shutil, sys, gzip
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent)); import study
b = study.harness(); b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'
dest = b.TESTER / 'MQL5/Experts/CalyxUSDJPYGP'; study.compile_(H / 'Dbg.mq5'); shutil.copy2(H / 'Dbg.ex5', dest / 'usdjpygp.ex5')
k = sys.argv[1]; a, e = sys.argv[2], sys.argv[3]
b.CONFIG.update(model=4, end_date=e, periods={'w': a}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty', timeout_seconds=1800,
                period='M1', expert_dir='CalyxUSDJPYGP', expert_file='usdjpygp.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': study.CASES['P_MAIN']}})
try: b.run_case(study.SYM, k, 'w')
except SystemExit as x: print('exit', x)
for l in gzip.open(H / 'native' / f'nw-{study.SYM}-{k}-w' / 'journal.txt.gz', 'rt', encoding='utf-8', errors='ignore'):
    if 'DBG' in l: print(l.strip()[30:170])
