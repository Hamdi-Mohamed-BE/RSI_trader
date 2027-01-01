"""2026-12-31 checks: NG = the new Packages/BestPlus16 no-guard wrapper (EX5 + SET as installed) on BTCUSD.ftm2 2020 -> (parity vs LIVE);
LIVE17 = the live long-only EA on the older FTMO BTC data (BTCUSD.o17 = FTMO export 2017-01-16 -> 2021-01-08, 24 h sessions) 2017-01-18 -> 2020-01-01."""
import importlib.util, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PKG = H.parent / '_00 Live profiles/Packages/BestPlus16'; LIVE = H.parent / '_00 Live profiles/Firm Profiles/EA/BTC Prior Day Breakout.ex5'
def set_inputs(p): return dict(l.split('=', 1) for l in p.read_text(encoding='utf-8-sig').splitlines() if '=' in l)
RUNS = {'NG': ('BTCUSD.ftm2', '2020-01-01', '2026-12-27', PKG / 'Experts/Calyx BestPlus16 - btc-prior-day-breakout.ex5', set_inputs(PKG / 'Sets/btc-prior-day-breakout.set')),
        'LIVE17': ('BTCUSD.o17', '2017-01-18', '2020-01-01', LIVE, dict(InpRiskPercent='0.5'))}
s = importlib.util.spec_from_file_location('r', H / 'run.py'); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
b = R.harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxBTCDay'; dest.mkdir(parents=True, exist_ok=True)
for v in sys.argv[1:] or RUNS:
    sym, a, z, ex5, inp = RUNS[v]; fn = f'pdh-{v.lower()}.ex5'; shutil.copy2(ex5, dest / fn); final = H / 'native' / f'{sym}-pdhl-{v}'
    if (final / 'trades.json.gz').exists(): continue
    b.CONFIG.update(model=1, end_date=z.replace('-', '.'), periods={'p': a.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                    timeout_seconds=7200, period='M1', expert_dir='CalyxBTCDay', expert_file=fn, controls={}, common_inputs={}, variants={v: {'label': v, 'inputs': inp}})
    try: b.run_case(sym, v, 'p')
    except SystemExit as x: print('run_case exit', x, flush=True)
    s_ = H / 'native' / f'nw-{sym}-{v}-p'
    if s_.exists(): shutil.move(str(s_), str(final))
    print('DONE', v, flush=True)
