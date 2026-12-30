"""Owner 2026-12-30: "run the FTMO sim on the new 18-chart Best Plus 16". FTMO-price streams 2022-01-03 -> 2026-12-15 (owner: FTMO prices only, FTMO studies from 2022):
  P15 = Best Plus 16 as built until today (15 charts), P18 = the new 30R+ roster (18 charts: - ORB VP VC, + NQ Box A1, Noise Band, Gold Range Breakout, Relative Strength).
Lanes (all native single-EA MT5 runs of the package EX5 + inputs on FTMO prices, Best 1-Step 13 Since 2019 build.py lane(): R from the initial SL, 5-minute marks, weekend / holiday flat):
  - Profiles Swap NightFollow 2026-12-29/INPUTS-CUR_NEW.json (FTMO real swaps; Nasdaq 5M, USDJPY London, ORB VP VC, ONB, Gold Breakout, MOM, Gotobi, NEB, Donchian, Range Breakout, NightFollow B)
  - FTMO vs Exness All EAs 2026-12-26/INPUTS-NAT_FS_STD.json (FTMO real swaps): NQ Box B2, BTC Gold Breakout
  - USDJPY Breakout NYC / Daily: native-spfix/<k>-ftm5 (USDJPY.ftm5 = FTMO prices + FTMO swaps; the 2021 spread fix does not touch 2022+)
  - EMA3, NQ Box A1, Noise Band, Relative Strength: native/<k>-FTMO (FTMO prices, Exness swap table clone -> swap NOT FTMO's; the three US100 EAs close the same day)
Commission per lot round trip: XAUUSD 6, USDJPY 5, US100 0 (FTMO measured). -> INPUTS-P15.json, INPUTS-P18.json, STREAMS.json"""
import importlib.util, json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc; FE = B / 'FTMO vs Exness All EAs 2026-12-26'; PS = B / 'Profiles Swap NightFollow 2026-12-29'
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
NS = load('ns', FE / 'native_streams.py'); BD = NS.BD; BD.H = FE
NS.CANON['USDJPY.ftm5'] = 'USDJPY'
W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = NS.bars('FTMO'); COM = {'USTEC': 0.0, 'XAUUSD': 6.0, 'USDJPY': 5.0}
pos0 = BD.positions
def positions(key):
    P = pos0(key)
    for p in P: p['sym'] = NS.CANON[p['sym']]
    return P
BD.positions = positions
def R(c): return BD.R(c)
def summ(cs):
    r = [R(x) for x in cs]; e = np.cumsum([R(x) for x in sorted(cs, key=lambda x: x['cl'] or 9e18)]); dd = float(np.max(np.maximum.accumulate(np.r_[0, e]) - np.r_[0, e]))
    return dict(trades=len(cs), per_month=round(len(cs) / 59.4, 1), R=round(sum(r), 1), PF=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), closed_dd_R=round(dd, 1))
cur = json.loads((PS / 'INPUTS-CUR_NEW.json').read_text()); std = json.loads((FE / 'INPUTS-NAT_FS_STD.json').read_text())
lanes = {}
for c in cur['candidates']: lanes.setdefault(c['ea'], []).append(c)
for c in std['candidates']:
    if c['ea'] in ('nq-box-b2', 'btc-gold-breakout-ql'): lanes.setdefault(c['ea'], []).append(c)
for key, nm, ea in (('usdjpy-breakout-nyc', '../native-spfix/usdjpy-breakout-nyc-ftm5', 'usdjpy-breakout-nyc'), ('usdjpy-breakout-daily', '../native-spfix/usdjpy-breakout-daily-ftm5', 'usdjpy-breakout-daily'),
                    ('ema3', 'ema3-FTMO', 'ema3'), ('nq-box-a1', 'nq-box-a1-FTMO', 'nq-box-a1'), ('noise-band-nasdaq', 'noise-band-nasdaq-FTMO', 'noise-band-nasdaq'), ('relative-strength', 'relative-strength-FTMO', 'rel-strength')):
    BD.NAME = {nm: ea}; cs, st, med = BD.lane(nm, W, BR)
    for c in cs: c['unit_commission'] -= COM[c['symbol']]
    cs = [c for c in cs if not (c['cl'] is not None and c['cl'] <= c['op'])]   # zero-length trades (engine bug 2026-12-26)
    lanes[ea] = cs
info = {ea: summ(cs) for ea, cs in sorted(lanes.items())}
for k, v in info.items(): print(f'{k:38s} {v}')
P15 = ['nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum', 'ema3', 'orb-volume-profile-volume-confirmed', 'overnight-bias-orb', 'gold-breakout-ql-a', 'twin-mom', 'usdjpy-gotobi',
       'viewer-ndq-nx', 'donchian-scalper-xau', 'gold-nightfollow-b', 'nq-box-b2', 'btc-gold-breakout-ql', 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily']
P18 = [e for e in P15 if e != 'orb-volume-profile-volume-confirmed'] + ['range-breakout-gold', 'nq-box-a1', 'noise-band-nasdaq', 'rel-strength']
for nm, ro in (('P15', P15), ('P18', P18)):
    assert all(e in lanes for e in ro), [e for e in ro if e not in lanes]
    allc = sorted([c for e in ro for c in lanes[e]], key=lambda c: (c['op'], c['ea']))
    (H / f'INPUTS-{nm}.json').write_text(json.dumps({a: b for a, b in std.items() if a != 'candidates'} | dict(candidates=allc, _note=nm), separators=(',', ':')), encoding='utf-8')
    info[nm] = summ(allc); print(nm, info[nm])
(H / 'STREAMS.json').write_text(json.dumps(info, indent=1))
