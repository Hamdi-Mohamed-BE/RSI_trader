"""Best Plus 16 out-of-sample stream 2017-01-02 -> 2022-01-03 from run_oos.py (window A nativeA/ 2017-2020, window B nativeB/ 2021).
Same lane() as the in-sample stream (Best 1-Step 13 Since 2019 build.py via FTMO Out Of Sample build_1720.py): R from the initial SL, 5-minute marks from the same feed's M1
closes, weekend / holiday flat cut (holiday table 2016-2027). Commission per lot round trip added (custom symbols charge none): XAUUSD 6, USDJPY 5, US100 0, BTCUSD = Exness median.
Marks bars: A = CalyxOOS *_ftmo1720 (gold / USDJPY / BTC) + US100_duka1720; B = US100_hyb2020 (= US100.h20), XAUUSD_duka2021 (= XAUUSD.d21), CalyxFTMO2 USDJPY_m1.spfix (= .ftm5),
CalyxFTMO2 BTCUSD_m1 (= .ftm2). Lane EA names = the in-sample stream's (sim guard keys). -> INPUTS-BP16OOS.json (gitignored), LANES.json"""
import importlib.util, json, os, statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = next(p for p in H.parents if p.name == 'BM Trading Robust Sets 2026-08-04'); UTC = timezone.utc
def find(n):
    for b in (B / 'studies', B):
        if (b / n).exists(): return b / n
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
BD = load('b13', find('Best 1-Step 13 Since 2019 2026-12-15') / 'build.py'); BD.H = H
EA = {'nasdaq-5m-candle-momentum': 'nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum': 'usdjpy-london-open-momentum', 'ema3': 'ema3', 'overnight-bias-orb': 'overnight-bias-orb',
      'gold-breakout-ql': 'gold-breakout-ql-a', 'morning-momentum': 'twin-mom', 'usdjpy-gotobi': 'usdjpy-gotobi', 'nasdaq-efficiency-breakout': 'viewer-ndq-nx',
      'donchian-scalper': 'donchian-scalper-xau', 'gold-nightfollow-b': 'gold-nightfollow-b', 'range-breakout-gold': 'range-breakout-gold', 'nq-box-b2': 'nq-box-b2',
      'btc-gold-breakout': 'btc-gold-breakout-ql', 'nq-box-a1': 'nq-box-a1', 'noise-band-nasdaq': 'noise-band-nasdaq', 'relative-strength': 'rel-strength',
      'usdjpy-breakout-nyc': 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily': 'usdjpy-breakout-daily',
      'us100-selective-orb-v3': 'us100-selective-orb-v3', 'xau-rsi-vwap': 'xau-rsi-vwap', 'orb-volume-profile-volume-confirmed': 'orb-volume-profile-volume-confirmed'}
BP = ['nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum', 'ema3', 'overnight-bias-orb', 'gold-breakout-ql', 'morning-momentum', 'usdjpy-gotobi', 'nasdaq-efficiency-breakout',
      'donchian-scalper', 'gold-nightfollow-b', 'range-breakout-gold', 'nq-box-b2', 'btc-gold-breakout', 'nq-box-a1', 'noise-band-nasdaq', 'relative-strength', 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily']
# Steady 12 one-click (14 charts): 9 shared EAs from the Best Plus 16 runs (same EX5 bytes + inputs, checked) + 5 runs of the Steady12 package (suffix -STD: Selective, RSI VWAP, ORB VP VC,
# and NQ B2 / BTC whose Steady12 EX5 bytes differ from the BestPlus16 compile)
STD = [('nasdaq-5m-candle-momentum', ''), ('usdjpy-london-open-momentum', ''), ('us100-selective-orb-v3', '-STD'), ('xau-rsi-vwap', '-STD'), ('orb-volume-profile-volume-confirmed', '-STD'),
       ('overnight-bias-orb', ''), ('gold-breakout-ql', ''), ('morning-momentum', ''), ('usdjpy-gotobi', ''), ('nasdaq-efficiency-breakout', ''), ('donchian-scalper', ''),
       ('range-breakout-gold', ''), ('nq-box-b2', '-STD'), ('btc-gold-breakout', '-STD')]
CANON = {'US100.o17': 'USTEC', 'XAUUSD.o17': 'XAUUSD', 'USDJPY.o17': 'USDJPY', 'BTCUSD.o17': 'BTCUSD', 'US100.h20': 'USTEC', 'XAUUSD.d21': 'XAUUSD', 'USDJPY.ftm5': 'USDJPY', 'BTCUSD.ftm2': 'BTCUSD'}
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
CF = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files'
BARS = {'A': {'USTEC': 'CalyxOOS/US100_duka1720_m1.bin', 'XAUUSD': 'CalyxOOS/XAUUSD_ftmo1720_m1.bin', 'USDJPY': 'CalyxOOS/USDJPY_ftmo1720_m1.bin', 'BTCUSD': 'CalyxOOS/BTCUSD_ftmo1720_m1.bin'},
        'B': {'USTEC': 'CalyxOOS/US100_hyb2020_m1.bin', 'XAUUSD': 'CalyxOOS/XAUUSD_duka2021_m1.bin', 'USDJPY': 'CalyxFTMO2/USDJPY_m1.spfix.bin', 'BTCUSD': 'CalyxFTMO2/BTCUSD_m1.bin'}}
WIN = {'A': (datetime(2016, 12, 31, 23, tzinfo=UTC), datetime(2020, 12, 31, 23, tzinfo=UTC)), 'B': (datetime(2021, 1, 3, 23, tzinfo=UTC), datetime(2022, 1, 2, 23, tzinfo=UTC))}


def bars(w):
    out = {}
    for c, f in BARS[w].items():
        a = np.fromfile(CF / f, dtype=DT); out[c] = (a['t'].astype(np.int64), a['c'])
    return out


def main():
    base = json.loads((find('Best 1-Step Add Range Breakout 2026-12-26') / 'INPUTS-STD_SW_EMA3.json').read_text())
    com = {'USTEC': 0.0, 'XAUUSD': 6.0, 'USDJPY': 5.0, 'BTCUSD': -statistics.median([c['unit_commission'] for c in base['candidates'] if c['symbol'] == 'BTCUSD'])}
    W = BD.load('wf', find('Best 1-Step Search 2026-11-11') / 'weekend_flat.py'); W.HOL = W.windows(range(2016, 2028)); pos0 = BD.positions
    def positions(key):
        P = pos0(key)
        for p in P: p['sym'] = CANON[p['sym']]
        return P
    BD.positions = positions; info = dict(commission_per_lot_rt=com); allc = []; per = defaultdict(list); lanes = {}
    for w in ('A', 'B'):
        BD.T0, BD.T1 = WIN[w][0].timestamp(), WIN[w][1].timestamp(); BR = bars(w)
        for k, sfx in [(k, '') for k in BP] + [(k, x) for k, x in STD if x]:
            ea = EA[k]; d = H / f'native{w}' / f'{k}-{w}{sfx}'
            if not (d / 'trades.json.gz').exists(): info[f'{w} {k}{sfx}'] = 'MISSING run'; print('MISSING', w, k, sfx, flush=True); continue
            nm = f'../native{w}/{k}-{w}{sfx}'; BD.NAME = {nm: ea}; cs, st, med = BD.lane(nm, W, BR)
            for c in cs: c['unit_commission'] -= com[c['symbol']]
            cs = [c for c in cs if not (c['cl'] is not None and c['cl'] <= c['op'])]   # zero-length trades (engine bug 2026-12-26)
            lanes.setdefault((k, sfx), []).extend(cs)
            if sfx: info[f'{w} {k}{sfx}'] = dict(trades=len(cs), R=round(sum(BD.R(c) for c in cs), 1)); print(w, k, sfx, info[f'{w} {k}{sfx}'], flush=True); continue
            allc += cs; per[ea] += cs; r = [BD.R(c) for c in cs]
            pf = sum(v for v in r if v > 0) / -sum(v for v in r if v < 0) if any(v < 0 for v in r) else None
            info[f'{w} {k}'] = dict(trades=len(cs), R=round(sum(r), 1), PF=round(pf, 3) if pf else None, transform=st); print(w, f'{k:30s}', info[f'{w} {k}'], flush=True)
    allc.sort(key=lambda c: (c['op'], c['ea']))
    meta = dict(year_begin_epoch=WIN['A'][0].timestamp(), year_end_exclusive_epoch=WIN['B'][1].timestamp(), window=['2017-01-02', '2022-01-03'])
    (H / 'INPUTS-BP16OOS.json').write_text(json.dumps(dict(meta, candidates=allc, _note='Best Plus 16 OOS 2017-2021 (build.py)'), separators=(',', ':')), encoding='utf-8')
    yr = defaultdict(lambda: defaultdict(float))
    for c in allc: yr[c['ea']][datetime.fromtimestamp(c['op'], UTC).year] += BD.R(c)
    info['per_ea_years'] = {ea: {y: round(v, 1) for y, v in sorted(d.items())} for ea, d in yr.items()}
    sc = sorted([c for k, x in STD for c in lanes.get((k, x), [])], key=lambda c: (c['op'], c['ea']))
    (H / 'INPUTS-STDOOS.json').write_text(json.dumps(dict(meta, candidates=sc, _note='Steady 12 OOS 2017-2021 (build.py)'), separators=(',', ':')), encoding='utf-8')
    r = [BD.R(c) for c in sc]; info['steady_total'] = dict(trades=len(sc), R=round(sum(r), 1)); print('STEADY', info['steady_total'])
    r = [BD.R(c) for c in allc]; info['total'] = dict(trades=len(allc), R=round(sum(r), 1), PF=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3))
    (H / 'LANES.json').write_text(json.dumps(info, indent=1)); print('TOTAL', info['total'])


if __name__ == '__main__': main()
