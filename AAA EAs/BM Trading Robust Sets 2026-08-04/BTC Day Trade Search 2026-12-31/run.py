"""2026-12-31 owner: "find a good BTC day trading strategy that works better than what we have now". Step 1 (no fitting): the Aggressive Top EAs (Packages/Aggressive
EX5 + inputs, UNCHANGED) on FTMO BTC prices (BTCUSD.ftm2 = FTMO-Server2 M1 export + FTMO swaps; custom symbol charges no commission -> analysis adds FTMO's measured
0.032% of notional per side), native Model 1, $100k, 0.5% of balance, 2020-01-01 -> latest. Skipped: Morning Momentum (fixed 75-point stop), Gotobi (USDJPY dates).
Baseline = the installed BTC lane (Gold Breakout QL on BTCUSD, weekdays) from FTMO vs Exness All EAs 2026-12-26 / BTC Commission Resim 2026-12-31. python run.py run"""
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; PKG = B / '_00 Live profiles/Packages/Aggressive'
START, END = '2020-01-01', '2026-12-27'; SYMS = ('BTCUSD.ftm2',); SKIP = {'morning-momentum', 'usdjpy-gotobi'}
TF = {1: 'M1', 5: 'M5', 10: 'M10', 15: 'M15', 30: 'M30', 60: 'H1', 240: 'H4'}


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    import subprocess, time
    real = subprocess.Popen

    class Waiting:   # 2026-12-20: since the MT5 build update the launched terminal64.exe restarts itself once, so the first process exits at once;
        def __init__(self, *a, **k): self.p = real(*a, **k); self.returncode = None   # wait until no isolated terminal is left (the test really finished)
        def wait(self, timeout=None):
            t0 = time.time(); self.p.wait(timeout=timeout); time.sleep(5)
            while b.isolated_running():
                if timeout and time.time() - t0 > timeout: raise subprocess.TimeoutExpired('terminal64', timeout)
                time.sleep(3)
            self.returncode = self.p.returncode; return self.returncode
        def terminate(self): self.p.terminate()
    import types; b.subprocess = types.SimpleNamespace(**{k: getattr(subprocess, k) for k in dir(subprocess) if not k.startswith('__')}); b.subprocess.Popen = Waiting   # run_nw only, not the real module
    return b


def entries(): return json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries']


def entries(): return json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries']


def run(only):
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxBTCDay'; dest.mkdir(parents=True, exist_ok=True)
    E = entries()
    for sym in SYMS:
        if only and sym not in only: continue
        for e in E:
            if e['key'] in SKIP: continue
            final = H / 'native' / f"{sym}-{e['key']}"
            if (final / 'trades.json.gz').exists(): continue
            fn = e['key'] + '.ex5'; shutil.copy2(PKG / e['expert'], dest / fn)
            inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
            if e['key'] == 'nasdaq-5m-candle-momentum': inp['InpRequireDIAgreement'] = 'true'
            b.CONFIG.update(model=1, end_date=END.replace('-', '.'), periods={'p': START.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150,
                            profile='Calyx Research Empty', timeout_seconds=21600, period=TF[int(e['period'])], expert_dir='CalyxBTCDay', expert_file=fn, controls={},
                            common_inputs={}, variants={e['key']: {'label': e['key'], 'inputs': {k: str(v) for k, v in inp.items()}}})
            try: b.run_case(sym, e['key'], 'p')
            except SystemExit as x: print('run_case exit', x, flush=True)
            s = H / 'native' / f"nw-{sym}-{e['key']}-p"
            if s.exists(): shutil.move(str(s), str(final))
            print('DONE', sym, e['key'], flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2:])
