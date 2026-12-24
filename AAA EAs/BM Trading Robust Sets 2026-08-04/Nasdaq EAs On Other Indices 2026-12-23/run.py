"""2026-12-23 owner: "let's try the top 5 strategies on nasdaq on different index like DAX, US30 etc and see if we find a good one".
The 5 USTEC EAs of the installed Best 1-Step (Packages/Best1Step EX5 + inputs, Nasdaq 5M DI ON as installed), UNCHANGED (New York clock, same point-based settings), on 24 h copies
of the broker's own M1 bars (US30.exm1 / US500.exm1 / USTEC.exm1 from ImportBroker*.mq5; DE30.exm1 from DAX 5am Box Raw), native Model 1, $100k, 0.5% of balance,
2020-01-01 -> 2026-12-19 excl. Custom symbols charge no commission: added in the analysis (Exness per lot round trip, measured). python run.py run [sym ...]"""
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; PKG = B / '_00 Live profiles/Packages/Best1Step'
START, END = '2020-01-01', '2026-12-19'; SYMS = ('USTEC.exm1', 'US30.exm1', 'US500.exm1', 'DE30.exm1')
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
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxNasIdx'; dest.mkdir(parents=True, exist_ok=True)
    E = [e for e in entries() if e['canonical'] == 'USTEC']
    for sym in SYMS:
        if only and sym not in only: continue
        for e in E:
            final = H / 'native' / f"{sym}-{e['key']}"
            if (final / 'trades.json.gz').exists(): continue
            fn = e['key'] + '.ex5'; shutil.copy2(PKG / e['expert'], dest / fn)
            inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
            if e['key'] == 'nasdaq-5m-candle-momentum': inp['InpRequireDIAgreement'] = 'true'
            b.CONFIG.update(model=1, end_date=END.replace('-', '.'), periods={'p': START.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150,
                            profile='Calyx Research Empty', timeout_seconds=21600, period=TF[int(e['period'])], expert_dir='CalyxNasIdx', expert_file=fn, controls={},
                            common_inputs={}, variants={e['key']: {'label': e['key'], 'inputs': {k: str(v) for k, v in inp.items()}}})
            try: b.run_case(sym, e['key'], 'p')
            except SystemExit as x: print('run_case exit', x, flush=True)
            s = H / 'native' / f"nw-{sym}-{e['key']}-p"
            if s.exists(): shutil.move(str(s), str(final))
            print('DONE', sym, e['key'], flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2:])
