import importlib.util, shutil, sys, gzip, re
from pathlib import Path
H = Path(__file__).resolve().parent; P = H.parent.parent
sys.path.insert(0, str(H.parent)); import study
b = study.harness(); b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
study.compile_(H / 'TickCount.mq5')
dest = b.TESTER / 'MQL5/Experts/CalyxUSDJPYGP'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(H / 'TickCount.ex5', dest / 'tickcount.ex5')
for k, (a, e) in {'Y2017': ('2017.12.28', '2018.01.03'), 'G2023': ('2023.03.23', '2023.03.28')}.items():
    b.CONFIG.update(model=4, end_date=e, periods={'d': a}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty', timeout_seconds=1800,
                    period='M1', expert_dir='CalyxUSDJPYGP', expert_file='tickcount.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': {}}})
    try: b.run_case(study.SYM, k, 'd')
    except SystemExit as x: print('exit', x)
    j = H / 'native' / f'nw-{study.SYM}-{k}-d' / 'journal.txt.gz'
    print(k, [l.split('DIAG ')[1] for l in gzip.open(j, 'rt', encoding='utf-8', errors='ignore') if 'DIAG 20' in l and ' 2' in l.split('DIAG ')[1][11:13]][:60])
