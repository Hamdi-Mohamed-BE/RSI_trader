# 2026-12-30 owner: "sim steady profile results for the last week and this week". Copy of Best 1-Step Last Week 2026-12-20/run.py: Packages/Steady12 (FIRM-STEADY12-20261229-NAS14), warm-up from 2026-12-01, end 2026-12-31 (tester data ends at the latest Exness quote).
# 2026-12-20 owner: last full week (2026-12-14 -> 12-18) on 10k and 100k FTMO, with and without guard. Copy of Best 1-Step 13 Since 2019 2026-12-15/run.py with START/END changed (warm-up from 2026-11-01).
"""2026-12-15 owner: "revert the profile as it was after the first audit" (13 EAs, commit 09ec1a685, DI ON default): copy of Best 1-Step Since 2019 2026-12-15 for that roster.
Owner 2026-12-15: "update all the data to be since start of 2019 till now on the pdf". Native MT5 runs of the INSTALLED Best 1-Step no-guard package
(Packages/Best1Step, BEST1STEP-20261215, 19 EAs) one EA per run: Exness isolated tester, Model 4 (every tick; generated before 2026, real from 2026-01-01), 150 ms,
$100k, RiskSupport 0.5% of balance (rounded up), no-opposite / news block OFF (the profile's weekend flat is applied later as a stream transform, as before).
2019-01-01 -> 2026-12-15 exclusive (tester data ends 2026-12-14 23:49 UTC; USTEC / UK100 history starts 2019-07-16).
python run.py run [key ...]"""
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; PKG = B / '_00 Live profiles/Packages' / os.environ.get('CALYX_PKG', 'Steady12')   # 2026-12-30: CALYX_PKG=Best1Step for the Current 12 run (same EX5 / SET files except Gold NightFollow B)
START, END = '2026-12-01', '2026-12-31'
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
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxSteadyWeeks'; dest.mkdir(parents=True, exist_ok=True)
    for e in entries():
        if only and e['key'] not in only: continue
        final = H / 'native' / e['key']
        if (final / 'trades.json.gz').exists(): continue
        fn = e['key'] + '.ex5'; shutil.copy2(PKG / e['expert'], dest / fn)
        inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        if e['key'] == 'nasdaq-5m-candle-momentum': inp['InpRequireDIAgreement'] = 'true'   # installers default DI ON (Package.json keeps false; -NasdaqDIFilter ON at install)
        b.CONFIG.update(model=4, end_date=END.replace('-', '.'), periods={'p': START.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150,
                        profile='Calyx Research Empty', timeout_seconds=21600, period=TF[int(e['period'])], expert_dir='CalyxSteadyWeeks', expert_file=fn, controls={},
                        common_inputs={}, variants={e['key']: {'label': e['key'], 'inputs': {k: str(v) for k, v in inp.items()}}})
        try: b.run_case(e['canonical'], e['key'], 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        src = H / 'native' / f"nw-{e['canonical']}-{e['key']}-p"
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', e['key'], flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2:])
