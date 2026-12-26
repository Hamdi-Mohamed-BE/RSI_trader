"""Owner 2026-12-26: "what does the new Nasdaq version return at 1% risk since 2019, DI ON and OFF, % graphs and trade counts".
New version = installed Nasdaq 5M (Packages/Best1Step EX5 + Package.json inputs: ATR6 stop, EMA120 trail from +0.5R, no TP, REPLACE carry), only InpRequireDIAgreement and
InpPortfolioPercent=1.0 (InpRiskPercent stays 0.5: RiskSupport calibration) changed. Native MT5 Model 1, USTEC.exm1 (24 h copy of Exness M1 bars, data from 2019-07-16),
2019-01-01 -> 2026-12-19, $100k compounding (1% of balance), 150 ms. Custom symbol: no commission."""
import importlib.util, shutil, sys
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('nidx', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); N = importlib.util.module_from_spec(s); s.loader.exec_module(N)
V = {'DION_1PCT': dict(InpRequireDIAgreement='true'), 'DIOFF_1PCT': dict(InpRequireDIAgreement='false')}
# 2026-12-26 owner "can you find it": QuantLab's video rules reproduced. Their 2025-01-24 trade (+785 pts) matches our VT run exactly; their 2025-03-07 trade holds Friday -> Monday
# and hits the full 8 ATR stop (-480), while our REPLACE carry closed it at Monday 09:35 (-268) -> the video takes NO new trade while one is open (carry mode 0 = skip).
QL = dict(InpRequireDIAgreement='false', InpInitialStopATR='8.0', InpUseATRTrailing='false', InpUseMATrailing='true', InpTrailMAPeriod='120', InpTrailMAMethod='1',
          InpTrailMAStartR='0.5', InpCloseAtSessionEnd='false', InpCarryMode='0')
V.update({'QL_TRAIL_SKIP': QL, 'QL_CLOSE': dict(QL, InpCloseAtSessionEnd='true'), 'QL_TRAIL_REPLACE': dict(QL, InpCarryMode='2')})
# 2026-12-26 owner "do it": installed version with QuantLab's skip-while-holding (carry mode 0) vs installed REPLACE (2).
V.update({'DION_SKIP': dict(InpRequireDIAgreement='true', InpCarryMode='0'), 'DIOFF_SKIP': dict(InpRequireDIAgreement='false', InpCarryMode='0')})
DEPOSIT = {'QL_TRAIL_SKIP': 10000, 'QL_CLOSE': 10000, 'QL_TRAIL_REPLACE': 10000}
if __name__ == '__main__':
    b = N.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'
    e = [x for x in N.entries() if x['key'] == 'nasdaq-5m-candle-momentum'][0]; dest = b.TESTER / 'MQL5/Experts/CalyxN5Since2019'; dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(N.PKG / e['expert'], dest / 'n5.ex5'); print('inputs', {k: e['inputs'].get(k) for k in ('InpUseMATrailing', 'InpTrailMAPeriod', 'InpTrailMAStartR', 'InpUseATRTrailing', 'InpCarryMode', 'InpInitialStopATR')}, flush=True)
    for k, ch in V.items():
        final = H / 'native' / k
        if (final / 'trades.json.gz').exists(): continue
        inp = dict(e['inputs']); inp.update(InpPortfolioPercent='1.0', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false'); inp.update(ch)
        b.CONFIG.update(model=1, end_date='2026.12.19', periods={'p': '2019.01.01'}, deposit=DEPOSIT.get(k, 100000), currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=21600, period='M5', expert_dir='CalyxN5Since2019', expert_file='n5.ex5', controls={}, common_inputs={},
                        variants={k: {'label': k, 'inputs': {a: str(v) for a, v in inp.items()}}})
        try: b.run_case('USTEC.exm1', k, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        src = H / 'native' / f'nw-USTEC.exm1-{k}-p'
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', k, flush=True)
