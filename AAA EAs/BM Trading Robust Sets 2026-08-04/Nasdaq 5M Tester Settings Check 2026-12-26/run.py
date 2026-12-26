"""Owner 2026-12-26 (reel DhaF77YB9DU, rational_edge MT5 tester settings: real ticks, random delay, forward 1/4) - ONE-OFF check, not a new default.
Installed Nasdaq 5M (Packages/Best1Step EX5 + inputs: ATR6 stop, EMA120 trail +0.5R, no TP, SKIP carry, DI ON), 1% of balance (InpPortfolioPercent 1.0), $100k, 2020-01-01 -> 2026-12-19.
A_M1_EXM1  = our usual: Model 1 on USTEC.exm1 (24 h copy of Exness M1 bars), 150 ms.
B_M4_150   = Model 4 (every tick based on real ticks) on broker USTEC, 150 ms.
C_M4_RAND  = Model 4 on broker USTEC, random delay (ExecutionMode=-1) = the reel's settings.
Forward 1/4 changes no trades for a fixed EA (no optimisation), so it is reported as the last quarter of each run (split in report.py)."""
import importlib.util, shutil
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('nidx', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); N = importlib.util.module_from_spec(s); s.loader.exec_module(N)
RUNS = {'A_M1_EXM1': ('USTEC.exm1', 1, 150), 'B_M4_150': ('USTEC', 4, 150), 'C_M4_RAND': ('USTEC', 4, -1)}
# 2026-12-26 addendum: B on broker USTEC is distorted by the tester's current (Christmas) session table applied to all history (8.6M 'market closed' rejections, 1,074 vs 1,315 trades);
# C on broker USTEC was stopped (disk full, same distortion; partial run in native-INVALID-C-stopped/). Random delay is tested on the clean 24 h symbol instead:
RUNS = {'A_M1_EXM1': ('USTEC.exm1', 1, 150), 'B_M4_150': ('USTEC', 4, 150), 'D_M1_RAND': ('USTEC.exm1', 1, -1), 'E_M1_0MS': ('USTEC.exm1', 1, 0)}
# Addendum 2: in Model 1 the delay cannot move the price (D = E = A exactly). Delay test on REAL recorded ticks: 2026 only (Exness real ticks start 2026-01), broker USTEC
# (still no Fridays: holiday session table), 150 ms vs random delay vs none, compared trade by trade on the same days.
START26 = {'F26_M4_150': ('USTEC', 4, 150), 'G26_M4_RAND': ('USTEC', 4, -1), 'H26_M4_0MS': ('USTEC', 4, 0)}
if __name__ == '__main__':
    b = N.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'
    e = [x for x in N.entries() if x['key'] == 'nasdaq-5m-candle-momentum'][0]; dest = b.TESTER / 'MQL5/Experts/CalyxN5TesterCheck'; dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(N.PKG / e['expert'], dest / 'n5.ex5')
    inp = dict(e['inputs']); inp.update(InpPortfolioPercent='1.0', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false', InpRequireDIAgreement='true')
    print('inputs', {k: inp.get(k) for k in ('InpUseMATrailing', 'InpTrailMAPeriod', 'InpTrailMAStartR', 'InpUseATRTrailing', 'InpCarryMode', 'InpInitialStopATR', 'InpRequireDIAgreement')}, flush=True)
    import sys
    if 'y2026' in sys.argv: RUNS = START26
    for k, (sym, model, delay) in RUNS.items():
        final = H / 'native' / k
        if (final / 'trades.json.gz').exists(): continue
        b.CONFIG.update(model=model, end_date='2026.12.19', periods={'p': '2026.01.01' if k in START26 else '2020.01.01'}, deposit=100000, currency='USD', execution_delay_ms=delay, profile='Calyx Research Empty',
                        timeout_seconds=21600, period='M5', expert_dir='CalyxN5TesterCheck', expert_file='n5.ex5', controls={}, common_inputs={},
                        variants={k: {'label': k, 'inputs': {a: str(v) for a, v in inp.items()}}})
        try: b.run_case(sym, k, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        src = H / 'native' / f'nw-{sym}-{k}-p'
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', k, flush=True)
