"""Live source parity (2026-12-26): `EA/Range Breakout Gold Live.mq5` (one run, InpClockMode 1 = EET by US DST from UTC, tester offset 0) vs the stitched research ledger (run.py
CRB_UTC2 / CRB_UTC3). LIVE_STOP = real stop orders (no-guard build), LIVE_VIRT = market entry at the break (guarded build). Same window / deposit / $500 risk as run.py.
Run from AAA EAs/EA store: uv run python "<this>" [compile] -> PARITY_LIVE.json"""
import gzip, importlib.util, json, shutil, sys
from datetime import datetime, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
N = load('nidx', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); C9 = load('c9', B / '_00 Live profiles/Core 9/build.py')
def us_dst(day):
    d = datetime.fromisoformat(day[:10]); y = d.year; m = datetime(y, 3, 1); s2 = m + timedelta(days=(6 - m.weekday()) % 7 + 7); n = datetime(y, 11, 1); s1 = n + timedelta(days=(6 - n.weekday()) % 7)
    return s2 <= d < s1
BASE = dict(InpStartHour='3', InpStartMin='5', InpEndHour='6', InpEndMin='5', InpCloseHour='18', InpCloseMin='55', InpStopPct='1.0', InpRiskMode='0', InpRiskMoney='500.0', InpRiskPercent='1.0',
            InpMaxTrades='1', InpClockMode='1', InpServerUtcOffsetHours='0', InpMagic='26122601', InpAdaptivePortfolioControls='false')
RUNS = {'LIVE_STOP': dict(BASE, InpVirtualStop='false'), 'LIVE_VIRT': dict(BASE, InpVirtualStop='true')}
if __name__ == '__main__':
    src = H / 'EA/Range Breakout Gold Live.mq5'
    if 'compile' in sys.argv: C9.compile_ea(src)
    b = N.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxRB2020'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(src.with_suffix('.ex5'), dest / 'rbl.ex5')
    for k, inp in RUNS.items():
        final = H / 'native' / k
        if (final / 'trades.json.gz').exists(): continue
        b.CONFIG.update(model=1, end_date='2026.12.19', periods={'p': '2020.01.01'}, deposit=50000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=21600, period='M5', expert_dir='CalyxRB2020', expert_file='rbl.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': inp}})
        try: b.run_case('XAUUSD.exm1', k, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        s = H / 'native' / f'nw-XAUUSD.exm1-{k}-p'
        if s.exists(): shutil.move(str(s), str(final))
    ref = sorted([t for h in (2, 3) for t in json.loads(gzip.open(H / 'native' / f'CRB_UTC{h}' / 'trades.json.gz').read()) if (h == 3) == us_dst(t['open_time'])], key=lambda t: t['open_time'])
    key = lambda t: (t['open_time'][:16], t['side']); R = {key(t): t for t in ref}; out = dict(reference=dict(trades=len(ref), net=round(sum(t['net_profit'] for t in ref), 2)))
    for k in RUNS:
        T = json.loads(gzip.open(H / 'native' / k / 'trades.json.gz').read()); L = {key(t): t for t in T}
        same = [x for x in L if x in R]; day = {(t['open_time'][:10], t['side']) for t in ref}; sday = sum((t['open_time'][:10], t['side']) in day for t in T)
        exact = sum(abs(L[x]['net_profit'] - R[x]['net_profit']) < 0.02 and L[x]['close_time'] == R[x]['close_time'] for x in same)
        out[k] = dict(trades=len(T), net=round(sum(t['net_profit'] for t in T), 2), same_open_minute_side=len(same), same_day_side=sday, identical_trades=exact,
                      only_live=len(set(L) - set(R)), only_reference=len(set(R) - set(L)))
        print(k, out[k], flush=True)
    print('reference', out['reference']); (H / 'PARITY_LIVE.json').write_text(json.dumps(out, indent=1))
