"""2026-12-22 owner: "same for usdjpy london with DI on and off, show me graphs and full table data". USDJPY London EA, three runs: DI ON + ADX20 (installed), DI OFF + ADX20, no filter (ADX and DI off).
Otherwise identical to the Nasdaq runs below. Native MT5 runs of the INSTALLED no-guard Nasdaq 5M EA
(Packages/Best1Step BEST1STEP-20261221-DONCHIAN-12EA, same EX5 as the guarded build's strategy code), USTEC M5, Exness isolated tester, Model 4, 150 ms, $100k, 0.5% of balance,
2019-01-01 -> 2026-12-15 exclusive (USTEC from 2019-07-16). Two runs, identical except InpRequireDIAgreement (ON = installer default since 2026-12-15, OFF).
Copy of Best 1-Step 13 Since 2019 2026-12-15/run.py with the restart-safe harness of Best 1-Step Last Week 2026-12-20. python run.py run"""
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; PKG = B / '_00 Live profiles/Packages/Best1Step'
START, END = '2019-01-01', '2026-12-15'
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


def run(only):
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxUJDI'; dest.mkdir(parents=True, exist_ok=True)
    e = next(x for x in entries() if x['key'] == 'usdjpy-london-open-momentum')
    for tag, di, adx in (('uj_dion', 'true', 'true'), ('uj_dioff', 'false', 'true'), ('uj_nofilter', 'false', 'false')):
        final = H / 'native' / tag
        if (final / 'trades.json.gz').exists(): continue
        fn = e['key'] + '.ex5'; shutil.copy2(PKG / e['expert'], dest / fn)
        inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false', InpRequireDIAgreement=di, InpUseADXFilter=adx)
        b.CONFIG.update(model=4, end_date=END.replace('-', '.'), periods={'p': START.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150,
                        profile='Calyx Research Empty', timeout_seconds=21600, period=TF[int(e['period'])], expert_dir='CalyxUJDI', expert_file=fn, controls={},
                        common_inputs={}, variants={tag: {'label': tag, 'inputs': {k: str(v) for k, v in inp.items()}}})
        try: b.run_case(e['canonical'], tag, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        src = H / 'native' / f"nw-{e['canonical']}-{tag}-p"
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', tag, flush=True)

if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2:])
