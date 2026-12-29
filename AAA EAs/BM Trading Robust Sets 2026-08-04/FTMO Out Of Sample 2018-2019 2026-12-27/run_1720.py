"""run_1720.py (owner "do 2017 start to 2020 end"): feeds O17 (*.o17, FTMO 2016-11 -> 2021-01 + Dukascopy US100) and DK17 (Dukascopy gold from 2017-10), dates 2017-01-02 -> 2021-01-01 (DK17 from 2017-10-02), folder native1720/.
Owner 2026-12-27 out-of-sample 2018-2019 (copy of FTMO vs Exness All EAs 2026-12-26/run.py, same EX5s / inputs / method; only feeds and dates changed):
OOS feed = XAUUSD.oos / USDJPY.oos / BTCUSD.oos (FTMO-Server2 prices 2017-09 -> 2020-01) + US100.oos (Dukascopy; FTMO has no US100 before 2021), FTMO swaps (cloned from *.ftm2);
DKO feed = XAUUSD.dko (Dukascopy gold) for the 4 gold EAs only (cross-check of old FTMO gold). Dates 2017-10-02 (warm-up) -> 2020-01-01 excl.; results counted from 2018-01-01.
--- original docstring follows ---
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
END = '2021-01-01'; TF = {1: 'M1', 5: 'M5', 10: 'M10', 15: 'M15', 30: 'M30', 60: 'H1', 240: 'H4'}
FEED = {'O17': {'USTEC': 'US100.o17', 'XAUUSD': 'XAUUSD.o17', 'USDJPY': 'USDJPY.o17', 'BTCUSD': 'BTCUSD.o17'}, 'DK17': {'XAUUSD': 'XAUUSD.dk17'}}
spec = importlib.util.spec_from_file_location('ni', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); NI = importlib.util.module_from_spec(spec); spec.loader.exec_module(NI)


def entries():
    out = []
    for pk in ('Best1Step', 'Steady12'):
        for e in json.loads((P / pk / 'Package.json').read_text(encoding='utf-8-sig'))['entries']:
            if pk == 'Best1Step' or e['key'] in ('nq-box-b2', 'btc-gold-breakout'): out.append(dict(e, pkg=pk))
    return out


import os
FEED['D21'] = {'XAUUSD': 'XAUUSD.d21'}   # 2026-12-28: Dukascopy gold 2021 only (check of the FTMO 2021 gold result), FEEDS=D21
def start(e, feed='O17'):
    if feed == 'D21': return '2021-01-04'
    return '2017-10-02' if (feed == 'DK17' or (e['canonical'] == 'USTEC' and os.environ.get('US100_FROM') == '2017-10')) else '2017-01-02'   # US100 data from 2017-10 until the extra download


def run(only):
    NI.H = H; b = NI.harness(); b.OUT = H / 'native1720'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxFTMOAll'; dest.mkdir(parents=True, exist_ok=True)
    for e in entries():
        if only and e['key'] not in only: continue
        for feed in os.environ.get('FEEDS', 'O17,DK17').split(','):
            if e['canonical'] not in FEED[feed]: continue
            sym = FEED[feed][e['canonical']]; name = f"{e['key']}-{feed}"; final = H / 'native1720' / name
            if (final / 'trades.json.gz').exists(): continue
            fn = e['key'] + '.ex5'; shutil.copy2(P / e['pkg'] / e['expert'], dest / fn)
            inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
            if e['key'] == 'nasdaq-5m-candle-momentum': inp['InpRequireDIAgreement'] = 'true'
            b.CONFIG.update(model=1, end_date=('2022-01-01' if feed == 'D21' else END).replace('-', '.'), periods={'p': start(e, feed).replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150,
                            profile='Calyx Research Empty', timeout_seconds=21600, period=TF[int(e['period'])], expert_dir='CalyxFTMOAll', expert_file=fn, controls={},
                            common_inputs={}, variants={name: {'label': name, 'inputs': {k: str(v) for k, v in inp.items()}}})
            try: b.run_case(sym, name, 'p')
            except SystemExit as x: print('run_case exit', x, flush=True)
            s = H / 'native1720' / f'nw-{sym}-{name}-p'
            if s.exists(): shutil.move(str(s), str(final))
            print('DONE', name, flush=True)
    print('RUN DONE', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2:])
