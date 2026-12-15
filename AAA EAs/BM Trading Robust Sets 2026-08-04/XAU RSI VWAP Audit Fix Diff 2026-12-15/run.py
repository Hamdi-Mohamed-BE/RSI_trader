"""Owner 2026-12-15: "apply and show the diff in results" for the CoTrader audit fix H10 on XAU RSI VWAP (VWAP reset on the UTC day + spread cap
10% of the stop distance). Research copy EA/Sources/rsi/Calyx RSI VWAP Audit Diff Research.mq5 = the installed no-guard wrapper (Packages/Best1Step,
current14 family) + two research inputs: InpResearchDayClock (0 = UTC day = fix, 1 = FTMO server day UTC+2/+3, US DST rule) and InpResearchSpreadCap.
Defaults (0, true) = installed code. Inputs otherwise = the package's xau-rsi-vwap entry, 0.5% of balance, $100k, 150 ms.
Exness XAUUSD (UTC server, the tested data): Model 4, 2019-01-01 -> 2026-12-15 (same as Best 1-Step 13 Since 2019): EX_NEW must equal that run.
FTMO XAUUSD.ftmo (read-only FTMO export, UTC clock, 24 h sessions): Model 1 (disk; as the FTMO vs Exness 5y runs), 2021-08-01 -> 2026-11-21.
Run from AAA EAs/EA store: uv run python "<this>" """
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; PKG = B / '_00 Live profiles/Packages/Best1Step'
EX5 = H / 'EA/Sources/rsi/Calyx RSI VWAP Audit Diff Research.ex5'
RUNS = {   # name: (symbol, model, start, end, day clock, spread cap)
    'EX_NEW': ('XAUUSD', 4, '2019.01.01', '2026.12.15', 0, True),
    'EX_NOCAP': ('XAUUSD', 4, '2019.01.01', '2026.12.15', 0, False),
    'F_OLD': ('XAUUSD.ftmo', 1, '2021.08.01', '2026.11.21', 1, False),
    'F_NEW': ('XAUUSD.ftmo', 1, '2021.08.01', '2026.11.21', 0, True),
    'F_DAYONLY': ('XAUUSD.ftmo', 1, '2021.08.01', '2026.11.21', 0, False),
    'F_CAPONLY': ('XAUUSD.ftmo', 1, '2021.08.01', '2026.11.21', 1, True),
}


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def run(only):
    e = [x for x in json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries'] if x['key'] == 'xau-rsi-vwap'][0]
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxRSIVWAPDiff'; dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(EX5, dest / 'rsi-vwap-diff.ex5')
    for name, (sym, model, a, z, day, cap) in RUNS.items():
        if only and name not in only: continue
        final = H / 'native' / name
        if (final / 'trades.json.gz').exists(): continue
        inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false',
                   InpResearchDayClock=str(day), InpResearchSpreadCap='true' if cap else 'false')
        b.CONFIG.update(model=model, end_date=z, periods={'p': a}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=14400, period='H1', expert_dir='CalyxRSIVWAPDiff', expert_file='rsi-vwap-diff.ex5', controls={}, common_inputs={},
                        variants={name: {'label': name, 'inputs': {k: str(v) for k, v in inp.items()}}})
        try: b.run_case(sym, name, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        src = H / 'native' / f'nw-{sym}-{name}-p'
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', name, flush=True)


if __name__ == '__main__':
    run(sys.argv[1:])
