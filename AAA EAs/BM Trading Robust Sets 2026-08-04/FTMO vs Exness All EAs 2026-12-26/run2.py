"""run2.py (2026-12-27, owner: "do the same for the rest of the profiles we have ... verify only the EAs we use on the profiles we have created"): the EAs of the
New Profiles folders not covered by run.py (Aggressive Top EAs, Profile A, Profile B, Best Plus 16), first package that has the key. Extra feeds: UK100 (Exness broker symbol),
DE30.exm1, US500.exm1 (Relative Strength reference), ETHUSD (Exness broker symbol) vs *.ftm2 (export2.py + ImportFTMO3.mq5). Run start = compare start - warm-up.
Owner 2026-12-26: "re run all the EAs we have on ftmo account and show difference in graphs, one by one".
All 14 EAs of the installed profiles (Packages/Best1Step 12 + Packages/Steady12 NQ Box B2 + BTC Gold Breakout), package EX5 + inputs UNCHANGED (Nasdaq 5M DI ON as installed),
each EA alone, native Model 1, $100k, 0.5% of balance, 150 ms, on TWO price feeds with identical 24 h sessions:
  EXNESS = USTEC.exm1 / XAUUSD.exm1 / USDJPY.exm1 (broker M1 copies used by the profile sims), BTCUSD broker symbol (no .exm1);
  FTMO   = US100.ftm2 / XAUUSD.ftm2 / USDJPY.ftm2 / BTCUSD.ftm2 (FTMO-Server2 M1 export, export.py + fix_clock.py, ImportFTMO2.mq5).
Dates: 2020-01-01 -> 2026-12-19 excl. (US100 EAs from 2021-02-01: FTMO US100 history starts 2021-01-21). Custom symbols charge no commission: analysis adds the measured FTMO
commission to BOTH feeds (gold $3, USDJPY $2.5 per lot per side, US100 0, BTC 0 = not measured), so the difference is the price feed (prices, bar spreads, gaps).
Weekend / holiday flat helper NOT applied (single-EA runs, both feeds alike). Run from AAA EAs/EA store: uv run python "<this>" run [key ...]"""
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; P = B / '_00 Live profiles/Packages'
END = '2026-12-19'; TF = {1: 'M1', 5: 'M5', 10: 'M10', 15: 'M15', 30: 'M30', 60: 'H1', 240: 'H4'}
FEED = {'EXNESS': {'USTEC': 'USTEC.exm1', 'XAUUSD': 'XAUUSD.exm1', 'USDJPY': 'USDJPY.exm1', 'BTCUSD': 'BTCUSD'},
        'FTMO': {'USTEC': 'US100.ftm2', 'XAUUSD': 'XAUUSD.ftm2', 'USDJPY': 'USDJPY.ftm2', 'BTCUSD': 'BTCUSD.ftm2'}}
spec = importlib.util.spec_from_file_location('ni', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); NI = importlib.util.module_from_spec(spec); spec.loader.exec_module(NI)


DONE1 = {'nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum', 'us100-selective-orb-v3', 'xau-rsi-vwap', 'orb-volume-profile-volume-confirmed', 'overnight-bias-orb',
         'gold-breakout-ql', 'morning-momentum', 'usdjpy-gotobi', 'nasdaq-efficiency-breakout', 'donchian-scalper', 'range-breakout-gold', 'nq-box-b2', 'btc-gold-breakout'}
FEED['EXNESS'].update(UK100='UK100', DE30='DE30.exm1', ETHUSD='ETHUSD'); FEED['FTMO'].update(UK100='UK100.ftm2', DE30='DE30.ftm2', ETHUSD='ETHUSD.ftm2')
REF = {'EXNESS': 'US500.exm1', 'FTMO': 'US500.ftm2'}
CSTART = {'USTEC': '2021-10-01', 'UK100': '2021-10-01', 'DE30': '2022-01-03', 'ETHUSD': '2023-07-01'}


def entries():
    out = []; seen = set(DONE1)
    for pk in ('Aggressive', 'ProfileA', 'ProfileB', 'BestPlus16'):
        for e in json.loads((P / pk / 'Package.json').read_text(encoding='utf-8-sig'))['entries']:
            if e['key'] not in seen: seen.add(e['key']); out.append(dict(e, pkg=pk))
    return out


def start(e): return {'USTEC': '2021-08-01', 'UK100': '2021-08-01', 'DE30': '2021-11-01', 'ETHUSD': '2023-05-01'}.get(e['canonical'], '2020-01-01')


def run(only):
    NI.H = H; b = NI.harness(); b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxFTMOAll2'; dest.mkdir(parents=True, exist_ok=True)
    for e in entries():
        if only and e['key'] not in only: continue
        for feed in ('EXNESS', 'FTMO'):
            sym = FEED[feed][e['canonical']]; name = f"{e['key']}-{feed}"; final = H / 'native' / name
            if (final / 'trades.json.gz').exists(): continue
            fn = e['key'] + '.ex5'; shutil.copy2(P / e['pkg'] / e['expert'], dest / fn)
            inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
            if e['key'] == 'nasdaq-5m-candle-momentum': inp['InpRequireDIAgreement'] = 'true'
            if 'InpRefSymbol' in inp: inp['InpRefSymbol'] = REF[feed]
            b.CONFIG.update(model=1, end_date=END.replace('-', '.'), periods={'p': start(e).replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150,
                            profile='Calyx Research Empty', timeout_seconds=21600, period=TF[int(e['period'])], expert_dir='CalyxFTMOAll2', expert_file=fn, controls={},
                            common_inputs={}, variants={name: {'label': name, 'inputs': {k: str(v) for k, v in inp.items()}}})
            try: b.run_case(sym, name, 'p')
            except SystemExit as x: print('run_case exit', x, flush=True)
            s = H / 'native' / f'nw-{sym}-{name}-p'
            if s.exists(): shutil.move(str(s), str(final))
            print('DONE', name, flush=True)
    print('RUN DONE', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2:])
