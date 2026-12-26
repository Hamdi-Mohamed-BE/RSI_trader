"""Owner 2026-12-26: "Range Breakout gold (BM Trading) full test since 2020". Clean-room rebuild `BM Range Breakout Gold Replication 2026-11-26/EA/Calyx Range Breakout.mq5` (version CRB =
first breakout only, no target, stop 1% of the range edge, close 18:55 EET, $500 fixed risk = 1R, parity 99.6/99.1% vs BM's EX5). Native MT5 Model 1 on XAUUSD.exm1 (24 h copy of Exness M1 bars,
no tester holiday sessions), 2020-01-01 -> 2026-12-19, $50k. EET clock: run at UTC+2 and at UTC+3, stitched by US DST (as Addendum 3 of the replication study). report.py -> RESULTS.json, BALANCE.png"""
import importlib.util, shutil
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; RB = B / 'BM Range Breakout Gold Replication 2026-11-26'
s = importlib.util.spec_from_file_location('nidx', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); N = importlib.util.module_from_spec(s); s.loader.exec_module(N)
CRB = dict(InpStartHour='3', InpStartMin='5', InpEndHour='6', InpEndMin='5', InpCloseHour='18', InpCloseMin='55', InpStopPct='1.0', InpRiskMode='0', InpRiskMoney='500.0',
           InpRiskPercent='1.0', InpMaxTrades='1', InpAdxMode='0', InpAdxTF='16385', InpAdxPeriod='14', InpAdxMin='25.0', InpAdxMax='25.0', InpMagic='2611270')
def cshift(inp, h):
    out = dict(inp)
    for k in ('InpStartHour', 'InpEndHour', 'InpCloseHour'): out[k] = str((int(inp[k]) + h) % 24)
    return out
if __name__ == '__main__':
    b = N.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxRB2020'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(RB / 'EA/Calyx Range Breakout.ex5', dest / 'crb.ex5')
    for h in (-2, -3):
        k = f'CRB_UTC{-h}'; final = H / 'native' / k
        if (final / 'trades.json.gz').exists(): continue
        b.CONFIG.update(model=1, end_date='2026.12.19', periods={'p': '2020.01.01'}, deposit=50000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=21600, period='M5', expert_dir='CalyxRB2020', expert_file='crb.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': cshift(CRB, h)}})
        try: b.run_case('XAUUSD.exm1', k, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        src = H / 'native' / f'nw-XAUUSD.exm1-{k}-p'
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', k, flush=True)
