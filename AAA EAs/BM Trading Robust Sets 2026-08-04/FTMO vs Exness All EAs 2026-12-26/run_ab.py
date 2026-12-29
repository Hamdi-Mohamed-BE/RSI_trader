"""Owner 2026-12-27 "run A and B". Same 14 EAs / package EX5 + inputs / harness as run.py (Nasdaq 5M DI ON, $100k, 0.5%, 150 ms), FTMO prices only.
B = full history, Model 1, <NAME>.ftm2 AFTER SetupFTMO4.mq5 set FTMO's real swaps (FTMO_SWAPS.json)          -> native-swap/<key>
A = 2026-09-22 -> 2026-12-19 (BTC from 2026-10-30, first FTMO BTC tick 10-29): Model 1 on .ftm2 vs Model 4 (real ticks) on .ftk -> native-tick/<key>-M1 / -M4
uv run python "<this>" B|A [key ...]"""
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('r0', H / 'run.py'); R0 = importlib.util.module_from_spec(s); s.loader.exec_module(R0)
SYM = {'USTEC': 'US100', 'XAUUSD': 'XAUUSD', 'USDJPY': 'USDJPY', 'BTCUSD': 'BTCUSD'}


def go(mode, only):
    NI = R0.NI; NI.H = H; b = NI.harness(); out = H / ('native-swap' if mode == 'B' else 'native-tick'); b.OUT = out; b.STATUS = out / 'status.json'; out.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxFTMOAll'; dest.mkdir(parents=True, exist_ok=True)
    jobs = []
    for e in R0.entries():
        if only and e['key'] not in only: continue
        n = SYM[e['canonical']]
        if mode == 'B': jobs.append((e, f'{n}.ftm2', 1, R0.start(e), R0.END, e['key']))
        else:
            st = '2026-10-30' if n == 'BTCUSD' else '2026-09-22'
            jobs += [(e, f'{n}.ftm2', 1, st, '2026-12-19', e['key'] + '-M1'), (e, f'{n}.ftk', 4, st, '2026-12-19', e['key'] + '-M4')]
    for e, sym, model, st, end, name in jobs:
        final = out / name
        if (final / 'trades.json.gz').exists(): continue
        fn = e['key'] + '.ex5'; shutil.copy2(R0.P / e['pkg'] / e['expert'], dest / fn)
        inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        if e['key'] == 'nasdaq-5m-candle-momentum': inp['InpRequireDIAgreement'] = 'true'
        b.CONFIG.update(model=model, end_date=end.replace('-', '.'), periods={'p': st.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150,
                        profile='Calyx Research Empty', timeout_seconds=21600, period=R0.TF[int(e['period'])], expert_dir='CalyxFTMOAll', expert_file=fn, controls={},
                        common_inputs={}, variants={name: {'label': name, 'inputs': {k: str(v) for k, v in inp.items()}}})
        try: b.run_case(sym, name, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        sdir = out / f'nw-{sym}-{name}-p'
        if sdir.exists(): shutil.move(str(sdir), str(final))
        print('DONE', name, flush=True)
    print('RUN DONE', mode, flush=True)


if __name__ == '__main__': go(sys.argv[1], sys.argv[2:])
