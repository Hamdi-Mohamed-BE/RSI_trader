"""Native MT5 runs of the ONB overnight research EA (EA/Sources/p4/Calyx ONB Overnight Research.mq5 = installed Best1Step ONB wrapper + 4 inputs, defaults = installed).
Same settings as Best 1-Step 13 Since 2019 2026-12-15/run.py: Exness isolated tester, Model 4, 150 ms, $100k, RiskSupport 0.5% of balance, no-opposite / news OFF,
package inputs of overnight-bias-orb (USTEC M15).
  PAR  = defaults, 2026-06-15 -> 2026-12-15: must equal the installed EX5 trades (Best 1-Step 13 Since 2019 native/overnight-bias-orb) in that window.
  NEW  = InpOnbHoldOvernight true, 24 h cap, break-even 1R, trail 2R (PICK.json ONB best), 2019-01-01 -> 2026-12-15.
python run.py PAR|NEW"""
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; PKG = B / '_00 Live profiles/Packages/Best1Step'
EX5 = H / 'EA/Sources/p4/Calyx ONB Overnight Research.ex5'
RUNS = {'PAR': ('2026.06.15', {}),
        'NEW': ('2019.01.01', dict(InpOnbHoldOvernight='true', InpOnbMaxHoldHours='24', InpOnbBreakEvenR='1.0', InpOnbTrailR='2.0'))}


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def run(name):
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxONBOvernight'; dest.mkdir(parents=True, exist_ok=True)
    e = next(x for x in json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries'] if x['key'] == 'overnight-bias-orb')
    final = H / 'native' / name
    if (final / 'trades.json.gz').exists(): print('exists', name); return
    shutil.copy2(EX5, dest / 'onb-overnight.ex5'); start, extra = RUNS[name]
    inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false', **extra)
    b.CONFIG.update(model=4, end_date='2026.12.15', periods={'p': start}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                    timeout_seconds=21600, period='M15', expert_dir='CalyxONBOvernight', expert_file='onb-overnight.ex5', controls={}, common_inputs={},
                    variants={name: {'label': name, 'inputs': {k: str(v) for k, v in inp.items()}}})
    try: b.run_case('USTEC', name, 'p')
    except SystemExit as x: print('run_case exit', x, flush=True)
    src = H / 'native' / f'nw-USTEC-{name}-p'
    if src.exists(): shutil.move(str(src), str(final))
    print('DONE', name, flush=True)


if __name__ == '__main__':
    for n in sys.argv[1:]: run(n)
