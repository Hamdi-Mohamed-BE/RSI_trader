"""Step 3 (owner 2026-12-27 "use FTMO prices as the main test data ... and try removing all too"): profile streams built DIRECTLY from the native single-EA runs of run.py
(package EX5 + inputs as installed) on FTMO prices (NAT_FT_*) and, same window and method, on Exness prices (NAT_EX_*), with Best 1-Step 13 Since 2019 build.py lane()
(R from the initial SL, 5-minute marks from the same feed's M1 closes, weekend / holiday flat cut). Window 2022-01-03 -> 2026-12-15 (FTMO US100 history starts 2021-09-15;
FTMO gold before ~Sep 2021 suspect). Commission per lot round trip: FTMO XAUUSD 6, USDJPY 5, US100 0 (measured), BTCUSD = Exness rate (ASSUMED, not measured on FTMO);
Exness exm1 symbols get the median Exness commission per lot of the installed streams; the Exness BTC broker run already charged its own commission.
Exness BTC marks use FTMO BTC bars (no Exness BTC M1 export; marks only). Variants: full roster and without Selective V3 + ORB VP VC + XAU RSI VWAP.
-> INPUTS-NAT_{FT,EX}_{CUR,STD}[_no3].json (gitignored), LANES_NAT.json"""
import importlib.util, json, os, statistics, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc
s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD)
BD.H = H; BD.T0 = datetime(2022, 1, 2, 23, tzinfo=UTC).timestamp(); BD.T1 = datetime(2026, 12, 14, 23, tzinfo=UTC).timestamp()
EA = {'nasdaq-5m-candle-momentum': 'nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum': 'usdjpy-london-open-momentum', 'us100-selective-orb-v3': 'us100-selective-orb-v3',
      'xau-rsi-vwap': 'xau-rsi-vwap', 'orb-volume-profile-volume-confirmed': 'orb-volume-profile-volume-confirmed', 'overnight-bias-orb': 'overnight-bias-orb',
      'gold-breakout-ql': 'gold-breakout-ql-a', 'morning-momentum': 'twin-mom', 'usdjpy-gotobi': 'usdjpy-gotobi', 'nasdaq-efficiency-breakout': 'viewer-ndq-nx',
      'donchian-scalper': 'donchian-scalper-xau', 'range-breakout-gold': 'range-breakout-gold', 'nq-box-b2': 'nq-box-b2', 'btc-gold-breakout': 'btc-gold-breakout-ql'}
CUR = ['nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum', 'us100-selective-orb-v3', 'xau-rsi-vwap', 'orb-volume-profile-volume-confirmed', 'overnight-bias-orb',
       'gold-breakout-ql', 'morning-momentum', 'usdjpy-gotobi', 'nasdaq-efficiency-breakout', 'donchian-scalper', 'range-breakout-gold']
STD = [k for k in CUR if k != 'nasdaq-5m-candle-momentum'] + ['nq-box-b2', 'btc-gold-breakout']
WEAK3 = {'us100-selective-orb-v3', 'orb-volume-profile-volume-confirmed', 'xau-rsi-vwap'}
CANON = {'US100.ftm2': 'USTEC', 'XAUUSD.ftm2': 'XAUUSD', 'USDJPY.ftm2': 'USDJPY', 'BTCUSD.ftm2': 'BTCUSD', 'USTEC.exm1': 'USTEC', 'XAUUSD.exm1': 'XAUUSD', 'USDJPY.exm1': 'USDJPY', 'BTCUSD': 'BTCUSD'}
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]


def bars(feed):
    F2 = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2'; out = {}
    for c, n in (('USTEC', 'US100'), ('XAUUSD', 'XAUUSD'), ('USDJPY', 'USDJPY'), ('BTCUSD', 'BTCUSD')):
        if feed == 'EXNESS' and c != 'BTCUSD':
            m = np.load(B / 'Best 1-Step Since 2019 2026-12-15' / 'bars' / f'{c}_m1.npy'); out[c] = (m[:, 0].astype(np.int64), m[:, 4])
        else:
            a = np.fromfile(F2 / f'{n}_m1.bin', dtype=DT); out[c] = (a['t'].astype(np.int64), a['c'])
    return out


def main():
    base = json.loads((B / 'Best 1-Step Add Range Breakout 2026-12-26/INPUTS-STD_SW_EMA3.json').read_text()); ex_com = {}
    for sym in ('USTEC', 'XAUUSD', 'USDJPY', 'BTCUSD'): ex_com[sym] = -statistics.median([c['unit_commission'] for c in base['candidates'] if c['symbol'] == sym])
    com = {'FTMO': {'USTEC': 0.0, 'XAUUSD': 6.0, 'USDJPY': 5.0, 'BTCUSD': ex_com['BTCUSD']}, 'EXNESS': {'USTEC': ex_com['USTEC'], 'XAUUSD': ex_com['XAUUSD'], 'USDJPY': ex_com['USDJPY'], 'BTCUSD': 0.0}}
    W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); pos0 = BD.positions; info = {'commission_per_lot_rt': com}
    def positions(key):
        P = pos0(key)
        for p in P: p['sym'] = CANON[p['sym']]
        return P
    BD.positions = positions; meta = dict(year_begin_epoch=BD.T0, year_end_exclusive_epoch=BD.T1, window=['2022-01-03', '2026-12-15'])
    SW = os.environ.get('NATSWAP') == '1'   # 2026-12-27 check B: FTMO runs with FTMO's real swaps (native-swap/<key>) -> NAT_FS_*
    for feed, tag in ((('FTMO', 'FS'),) if SW else (('FTMO', 'FT'), ('EXNESS', 'EX'))):
        BR = bars(feed); lanes = {}
        for k in sorted(set(CUR) | set(STD)):
            nm = f'../native-swap/{k}' if SW else f'{k}-{feed}'; BD.NAME = {nm: EA[k]}; cs, st, med = BD.lane(nm, W, BR)
            for c in cs: c['unit_commission'] -= com[feed][c['symbol']]
            lanes[k] = cs; r = [BD.R(c) for c in cs]
            info[f'{tag} {k}'] = dict(trades=len(cs), R=round(sum(r), 1), PF=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), transform=st)
            print(tag, f'{k:38s}', info[f'{tag} {k}'], flush=True)
        for prof, roster in (('CUR', CUR), ('STD', STD)):
            for suf, keep in (('', roster), ('_no3', [k for k in roster if k not in WEAK3])):
                allc = sorted([c for k in keep for c in lanes[k]], key=lambda c: (c['op'], c['ea']))
                (H / f'INPUTS-NAT_{tag}_{prof}{suf}.json').write_text(json.dumps(dict(meta, candidates=allc, _note=f'native {feed} {prof}{suf} (native_streams.py)'), separators=(',', ':')), encoding='utf-8')
                r = [BD.R(c) for c in allc]; info[f'NAT_{tag}_{prof}{suf}'] = dict(trades=len(allc), R=round(sum(r), 1)); print(f'NAT_{tag}_{prof}{suf}', info[f'NAT_{tag}_{prof}{suf}'], flush=True)
    (H / ('LANES_NAT_FS.json' if SW else 'LANES_NAT.json')).write_text(json.dumps(info, indent=1))


if __name__ == '__main__': main()
