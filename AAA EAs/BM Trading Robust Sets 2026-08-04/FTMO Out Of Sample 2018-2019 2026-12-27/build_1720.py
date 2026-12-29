"""build_1720.py = 2017-01-01 -> 2021-01-01 version (native1720/, *.o17 bins; US100 EAs only from 2017-10-02 unless the extra Dukascopy download is done; O17 feed only).
Profile streams 2018-01-01 -> 2020-01-01 from the native OOS runs (run_oos.py), same lane() as FTMO vs Exness All EAs 2026-12-26/native_streams.py (R from the initial SL,
5-minute marks from the same feed's M1 closes, weekend / holiday flat cut; holiday table extended to 2017-2018). FTMO commission per lot round trip: XAUUSD 6, USDJPY 5, US100 0,
BTCUSD = the Exness median (not measured on FTMO, as before). Custom symbols charge none in the tester, so it is added here.
Streams: OOS_{CUR,STD} (gold on FTMO prices) and DKO_{CUR,STD} (the 5 gold EAs on Dukascopy gold instead; all else identical).
Slippage (owner: "use the ftmo costs and slippage"): sim_oos.py subtracts 0.008R (measured on the owner's FTMO account) or 0.04R (stress) per trade.
-> INPUTS-{OOS,DKO}_{CUR,STD}.json (gitignored), LANES_OOS.json"""
import importlib.util, json, os, statistics
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc
s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD)
BD.H = H; BD.T0 = datetime(2016, 12, 31, 23, tzinfo=UTC).timestamp(); BD.T1 = datetime(2020, 12, 31, 23, tzinfo=UTC).timestamp()
s = importlib.util.spec_from_file_location('ns', B / 'FTMO vs Exness All EAs 2026-12-26/native_streams.py'); NS = importlib.util.module_from_spec(s); s.loader.exec_module(NS)
EA, CUR, STD = NS.EA, NS.CUR, NS.STD
CANON = {'US100.o17': 'USTEC', 'XAUUSD.o17': 'XAUUSD', 'USDJPY.o17': 'USDJPY', 'BTCUSD.o17': 'BTCUSD', 'XAUUSD.dk17': 'XAUUSD'}
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
F = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxOOS'


def bars(gold_file):
    out = {}
    for c, f in (('USTEC', 'US100_duka1720_m1.bin'), ('XAUUSD', gold_file), ('USDJPY', 'USDJPY_ftmo1720_m1.bin'), ('BTCUSD', 'BTCUSD_ftmo1720_m1.bin')):
        a = np.fromfile(F / f, dtype=DT); out[c] = (a['t'].astype(np.int64), a['c'])
    return out


def main():
    base = json.loads((B / 'Best 1-Step Add Range Breakout 2026-12-26/INPUTS-STD_SW_EMA3.json').read_text())
    btc_com = -statistics.median([c['unit_commission'] for c in base['candidates'] if c['symbol'] == 'BTCUSD'])
    com = {'USTEC': 0.0, 'XAUUSD': 6.0, 'USDJPY': 5.0, 'BTCUSD': btc_com}
    W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); W.HOL = W.windows(range(2016, 2028)); pos0 = BD.positions; info = {'commission_per_lot_rt': com}
    def positions(key):
        P = pos0(key)
        for p in P: p['sym'] = CANON[p['sym']]
        return P
    BD.positions = positions; meta = dict(year_begin_epoch=BD.T0, year_end_exclusive_epoch=BD.T1, window=['2017-01-01', '2021-01-01'])
    lanes = {}
    for feed, gold in (('O17', 'XAUUSD_ftmo1720_m1.bin'),):
        BR = bars(gold)
        for k in sorted(set(CUR) | set(STD)):
            f = feed
            nm = f'../native1720/{k}-{f}'   # BD.positions reads H/native/<key>
            if not (H / 'native1720' / f'{k}-{f}' / 'trades.json.gz').exists(): print('MISSING', nm); lanes[(feed, k)] = []; continue
            BD.NAME = {nm: EA[k]}; cs, st, med = BD.lane(nm, W, BR)
            for c in cs: c['unit_commission'] -= com[c['symbol']]
            lanes[(feed, k)] = cs; r = [BD.R(c) for c in cs]
            pf = sum(v for v in r if v > 0) / -sum(v for v in r if v < 0) if any(v < 0 for v in r) else None
            info[f'{feed} {k}'] = dict(trades=len(cs), R=round(sum(r), 1), PF=round(pf, 3) if pf else None, transform=st); print(feed, f'{k:38s}', info[f'{feed} {k}'], flush=True)
        for prof, roster in (('CUR', CUR), ('STD', STD)):
            allc = sorted([c for k in roster for c in lanes[(feed, k)]], key=lambda c: (c['op'], c['ea']))
            (H / f'INPUTS-{feed}_{prof}.json').write_text(json.dumps(dict(meta, candidates=allc, _note=f'2017-2020 {feed} {prof} (build_1720.py)'), separators=(',', ':')), encoding='utf-8')
            r = [BD.R(c) for c in allc]; info[f'{feed}_{prof}'] = dict(trades=len(allc), R=round(sum(r), 1)); print(f'{feed}_{prof}', info[f'{feed}_{prof}'], flush=True)
    (H / 'LANES_1720.json').write_text(json.dumps(info, indent=1))


GOLD = {'xau-rsi-vwap', 'orb-volume-profile-volume-confirmed', 'gold-breakout-ql', 'donchian-scalper', 'range-breakout-gold'}
def NS_GOLD(k): return k in GOLD


if __name__ == '__main__': main()
