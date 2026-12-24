"""Native runs for RULES.md. python run.py [variant ...]   |   python run.py dkm1  = CUR / VT / VC again on USTEC.dkm1 (24 h custom copy of Dukascopy M1 bars, NQ Box Optimization 2026-12-23) as a second data source"""
import importlib.util, json, shutil, sys
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('nidx', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); N = importlib.util.module_from_spec(s); s.loader.exec_module(N)
PKG = N.PKG; SYM = 'USTEC.exm1'
VT = dict(InpRequireDIAgreement='false', InpInitialStopATR='8.0', InpUseATRTrailing='false', InpUseMATrailing='true', InpTrailMAPeriod='120', InpTrailMAMethod='1', InpTrailMAStartR='0.5', InpCloseAtSessionEnd='false')
V = {'CUR': dict(InpRequireDIAgreement='true'), 'CUR_DIOFF': dict(InpRequireDIAgreement='false'), 'VT': VT, 'VC': dict(VT, InpCloseAtSessionEnd='true'),
     'VT_DION': dict(VT, InpRequireDIAgreement='true'), 'VC_DION': dict(VT, InpCloseAtSessionEnd='true', InpRequireDIAgreement='true')}


def main(only):
    global SYM
    dk = only[:1] == ['dkm1']
    if dk: SYM = 'USTEC.dkm1'; only = ['CUR', 'VT', 'VC']
    b = N.harness(); N.H = H; b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'
    e = [x for x in N.entries() if x['key'] == 'nasdaq-5m-candle-momentum'][0]; dest = b.TESTER / 'MQL5/Experts/CalyxN5Video'; dest.mkdir(parents=True, exist_ok=True)
    fn = 'n5video.ex5'; shutil.copy2(PKG / e['expert'], dest / fn)
    for k, ch in V.items():
        if only and k not in only: continue
        final = H / 'native' / (k + ('@dkm1' if dk else ''))
        if (final / 'trades.json.gz').exists(): continue
        inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false', **ch)
        b.CONFIG.update(model=1, end_date=N.END.replace('-', '.'), periods={'p': N.START.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150,
                        profile='Calyx Research Empty', timeout_seconds=21600, period='M5', expert_dir='CalyxN5Video', expert_file=fn, controls={}, common_inputs={},
                        variants={k: {'label': k, 'inputs': {a: str(v) for a, v in inp.items()}}})
        try: b.run_case(SYM, k, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        src = H / 'native' / f'nw-{SYM}-{k}-p'
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', k, flush=True)


if __name__ == '__main__': main(sys.argv[1:])
