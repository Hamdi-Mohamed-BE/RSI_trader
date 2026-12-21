"""2026-12-21 Gold Donchian Scalper (no-guard wrapper of Packages/Best1Step) vs the research EA. Native Model 4 (real ticks 2026, generated before), $100k, 0.5% of balance, 2020-01-01 -> 2026-12-19.
RESEARCH = research EX5 at 0.5%; STEP0 = wrapper with InpTrailMinStepPct 0 (must equal RESEARCH trade for trade); BUILD = wrapper as installed (InpTrailMinStepPct 10).
Writes PARITY_DONCHIAN.json. Run from AAA EAs/EA store: uv run python "<this>" """
import gzip, importlib.util, json, os, re, shutil, subprocess, time
from collections import Counter
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parents[2]; PKG = B / '_00 Live profiles/Packages/Best1Step'; RAW = B / 'Donchian Scalper Raw 2026-12-20'
spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
b.ROOT = H; b.OUT = H / 'native-donchian'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)


_real = subprocess.Popen


class Waiting:   # since the MT5 build update the launched terminal restarts itself once: wait until no isolated terminal is left
    def __init__(self, *a, **k): self.p = _real(*a, **k); self.args = a[0] if a else None; self.pid = self.p.pid; self.returncode = None
    def poll(self):
        if self.p.poll() is None: return None
        if not hasattr(self, 't'): self.t = time.time()
        if b.isolated_running(): self.t = time.time(); return None
        if time.time() - self.t < 8: return None
        self.returncode = self.p.returncode; return self.returncode
    def wait(self, timeout=None):
        t0 = time.time()
        while self.poll() is None:
            if timeout and time.time() - t0 > timeout: raise subprocess.TimeoutExpired(self.args, timeout)
            time.sleep(1)
        return self.returncode
    def __getattr__(self, n): return getattr(self.p, n)


import types; b.subprocess = types.SimpleNamespace(**{k: getattr(subprocess, k) for k in dir(subprocess) if not k.startswith('__')}); b.subprocess.Popen = Waiting


def key(t): return (t['open_time'], t['close_time'], t['side'], round(t['open_price'], 2), round(t['close_price'], 2), t.get('volume'))


def main():
    assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxB1Donchian'; dest.mkdir(parents=True, exist_ok=True)
    e = next(x for x in json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries'] if x['key'] == 'donchian-scalper')
    shutil.copy2(PKG / e['expert'], dest / 'build.ex5'); shutil.copy2(RAW / 'EA/Donchian Scalper.ex5', dest / 'research.ex5')
    raw = {k: v for k, v in e['inputs'].items() if not k.startswith(('InpPortfolio', 'InpCalyx')) and k not in ('InpTrailMinStepPct', 'InpAdaptivePortfolioControls')}
    cases = dict(RESEARCH=('research.ex5', raw), STEP0=('build.ex5', dict(e['inputs'], InpTrailMinStepPct='0.0')), BUILD=('build.ex5', dict(e['inputs']))); T = {}; out = {}
    for k, (fn, inp) in cases.items():
        final = b.OUT / k
        if not (final / 'trades.json.gz').exists():
            b.CONFIG.update(model=4, end_date='2026.12.19', periods={'p': '2020.01.01'}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty', timeout_seconds=7200, period='M1',
                            expert_dir='CalyxB1Donchian', expert_file=fn, controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': {a: str(v) for a, v in inp.items()}}})
            try: b.run_case('XAUUSD', k, 'p')
            except SystemExit as x: print('run_case exit', x, flush=True)
            shutil.move(str(b.OUT / f'nw-XAUUSD-{k}-p'), str(final))
        T[k] = json.load(gzip.open(final / 'trades.json.gz')); j = gzip.open(final / 'journal.txt.gz', 'rt', encoding='utf-8', errors='replace').read()
        days = Counter(re.findall(r'(\d{4}\.\d\d\.\d\d) \d\d:\d\d:\d\d\s+position modified', j)); fails = len(re.findall(r'DCS trail modify failed', j))
        net = sum(t['net_profit'] for t in T[k])
        out[k] = dict(trades=len(T[k]), net=round(net, 2), stop_changes=sum(days.values()), most_on_one_day=max(days.values(), default=0), failed_changes=fails, comments=sorted({t.get('entry_comment', '')[:24] for t in T[k]})[:3]); print(k, out[k], flush=True)
    K = {k: [key(t) for t in v] for k, v in T.items()}
    out['STEP0_equals_RESEARCH'] = K['STEP0'] == K['RESEARCH']; out['identical_trades'] = sum(1 for x in K['STEP0'] if x in set(K['RESEARCH']))
    ent = {k: [(x[0], x[2], x[3]) for x in v] for k, v in K.items()}; out['BUILD_same_entries'] = sum(1 for x in ent['BUILD'] if x in set(ent['RESEARCH']))
    (H / 'PARITY_DONCHIAN.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps({k: v for k, v in out.items() if not isinstance(v, dict)}))


if __name__ == '__main__': main()
