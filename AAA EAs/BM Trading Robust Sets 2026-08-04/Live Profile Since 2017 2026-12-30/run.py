"""Owner 2026-12-30: "show their equity since 2017 in graphs and combined graphs equity with exness real prices" + "order them by % return on 1% risk per trade".
Live Profile (Packages/Live13) 13 EAs. The 2020-01-01 -> 2026-12-19 part = the Live Profile 10K native runs (Exness .exm1, package EX5 + inputs, $100k, 0.5%, Model 1).
This script adds the EARLIER part, same harness / EX5 / inputs, native Model 1:
  gold + USDJPY EAs: Exness's own bars XAUUSD.ex17 / USDJPY.ex17 (ImportBroker17_*.mq5, 24 h sessions), 2017-01-01 -> 2020-01-01;
  Nasdaq EAs: Exness has NO Nasdaq before 2019-07-16 -> US100.o17 (Dukascopy prices) 2017-01-02 -> 2019-07-16, then USTEC.exm1 (Exness) 2019-07-16 -> 2020-01-01;
  Relative Strength (needs US500): Exness only, 2019-07-16 -> 2020-01-01 (US500.exm1 reference); DAX 5am Box: Exness DE30.ex17 from its first bar -> 2020-01-01.
-> native/<key>-<segment>"""
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('l10', B / 'Live Profile 10K 2026-12-29/run.py'); L = importlib.util.module_from_spec(s); s.loader.exec_module(L)
LIVE = [e['key'] for e in json.loads((B / '_00 Live profiles/Packages/Live13/Package.json').read_text(encoding='utf-8-sig'))['entries']]
LIVE += [k for k in sys.argv[2:]]   # extra keys (2026-12-30: usdjpy-breakout-daily)
GOLDJPY = {'XAUUSD': 'XAUUSD.ex17', 'USDJPY': 'USDJPY.ex17'}


def jobs():
    out = []
    for e in L.entries():
        if e['key'] not in LIVE: continue
        c = e['canonical']
        if c in GOLDJPY: out.append((e, GOLDJPY[c], '2017-01-01', '2020-01-01', 'exness'))
        elif c == 'DE30': out.append((e, 'DE30.ex17', '2019-07-01', '2020-01-01', 'exness'))
        elif e['key'] == 'relative-strength': out.append((e, 'USTEC.exm1', '2019-07-16', '2020-01-01', 'exness'))
        else: out += [(e, 'US100.o17', '2017-01-02', '2019-07-16', 'dukascopy'), (e, 'USTEC.exm1', '2019-07-16', '2020-01-01', 'exness')]
    return out


def run():
    NI = L.NI; NI.H = H; b = NI.harness(); b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxLive17'; dest.mkdir(parents=True, exist_ok=True)
    for e, sym, st, en, seg in jobs():
        name = f"{e['key']}-{seg}"; final = H / 'native' / name
        if (final / 'trades.json.gz').exists(): continue
        fn = e['key'] + '.ex5'; shutil.copy2(L.P / e['pkg'] / e['expert'], dest / fn)
        inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        if e['key'] == 'nasdaq-5m-candle-momentum': inp['InpRequireDIAgreement'] = 'true'
        if 'InpRefSymbol' in inp: inp['InpRefSymbol'] = 'US500.exm1'
        b.CONFIG.update(model=1, end_date=en.replace('-', '.'), periods={'p': st.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150,
                        profile='Calyx Research Empty', timeout_seconds=21600, period=L.TF[int(e['period'])], expert_dir='CalyxLive17', expert_file=fn, controls={},
                        common_inputs={}, variants={name: {'label': name, 'inputs': {k: str(v) for k, v in inp.items()}}})
        try: b.run_case(sym, name, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        sd = H / 'native' / f'nw-{sym}-{name}-p'
        if sd.exists(): shutil.move(str(sd), str(final))
        print('DONE', name, sym, flush=True)
    print('RUN DONE', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'list':
        for e, sym, st, en, seg in jobs(): print(e['key'], e['pkg'], sym, st, en, seg)
    else: run()
