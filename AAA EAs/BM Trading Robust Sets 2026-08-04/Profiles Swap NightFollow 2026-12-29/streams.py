"""Owner 2026-12-29: remove XAU RSI VWAP + US100 Selective ORB V3 from Best Plus 16, Steady 12 and Current 12 and add Gold NightFollow B (stage B: reference 14:00 NY, entry 02:00 NY, follow,
1.5% stop, trail 1 daily ATR from +0.5R, out 14:00 NY; native lane Gold NightFollow Optimization 2026-12-28/stageB/native).
Streams (OLD = as built, NEW = minus the two + NightFollow B):
  P16_* = Best Plus 16 stream used for its sims (Best 1-Step Nasdaq Skip 2026-12-26/INPUTS-SK_ADD16, Exness-price native runs, 2020-01-01 -> 2026-12-15) MINUS the zero-length trade
          usdjpy-breakout-daily|1451 (engine kept it open forever: earlier guarded funded results after 2025-06-22 understated); NightFollow lane 2020 on = FTMO gold, 2021 Dukascopy (XAUUSD.d21).
  CUR_* / STD_* = FTMO-price streams with FTMO real swaps (FTMO vs Exness All EAs 2026-12-26/INPUTS-NAT_FS_{CUR,STD}, 2022-01-03 -> 2026-12-15); NightFollow lane from the FTMO run only.
Lanes with Best 1-Step 13 Since 2019 build.py lane() (R from the initial stop, 5-minute marks, weekend / holiday flat cut), FTMO commission $6 / lot round trip. -> INPUTS-*.json, STREAMS.json"""
import importlib.util, json, os
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc; FE = B / 'FTMO vs Exness All EAs 2026-12-26'; NF = B / 'Gold NightFollow Optimization 2026-12-28/stageB'
DROP = {'xau-rsi-vwap', 'us100-selective-orb-v3'}; NFEA = 'gold-nightfollow-b'
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
BD = load('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); NS = load('ns', FE / 'native_streams.py')
W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); DT = NS.DT
def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']
def ts(y, m, d): return datetime(y, m, d, tzinfo=UTC).timestamp()

BR = NS.bars('FTMO'); t, c = BR['XAUUSD']; CF = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files'
d = np.fromfile(CF / 'CalyxOOS/XAUUSD_duka2021_m1.bin', dtype=DT); a21, b21 = ts(2021, 1, 1), ts(2022, 1, 1)
keep = (t < a21) | (t >= b21); dm = (d['t'] >= a21) & (d['t'] < b21); tt = np.r_[t[keep], d['t'][dm].astype(np.int64)]; cc = np.r_[c[keep], d['c'][dm]]; o = np.argsort(tt, kind='stable')
BR = dict(BR, XAUUSD=(tt[o], cc[o]))   # marks: Dukascopy closes in 2021 (FTMO 2021 gold has bad spikes)
pos0 = BD.positions
def positions(key):
    P = pos0(key)
    for p in P: p['sym'] = 'XAUUSD'
    return P
BD.positions = positions; BD.H = NF; info = {}
def lane(key, t0, t1, years=None):
    BD.T0, BD.T1 = t0, t1; BD.NAME = {key: NFEA}; cs, st, med = BD.lane(key, W, BR)
    for x in cs: x['unit_commission'] -= 6.0
    if years: cs = [x for x in cs if years(datetime.fromtimestamp(x['op'], UTC).year)]
    for x in cs: x['id'] = x['id'].replace(f'{NFEA}|', f"{NFEA}|{key.split('.')[1][:4]}-")
    return cs
T1 = ts(2026, 12, 14) + 23 * 3600; T20 = ts(2019, 12, 31) + 23 * 3600; T22 = ts(2022, 1, 2) + 23 * 3600
nf20 = lane('nw-XAUUSD.ftm2-MAIN-all', T20, T1, lambda y: y != 2021) + lane('nw-XAUUSD.d21-MAIN-all', T20, T1, lambda y: y == 2021); nf20.sort(key=lambda x: x['op'])
nf22 = lane('nw-XAUUSD.ftm2-MAIN-all', T22, T1)
def summ(cs):
    r = [R(x) for x in cs]; e = np.cumsum([R(x) for x in sorted(cs, key=lambda x: x['cl'] or 9e18)]); dd = float(np.max(np.maximum.accumulate(np.r_[0, e]) - np.r_[0, e]))
    return dict(trades=len(cs), R=round(sum(r), 1), PF=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), closed_dd_R=round(dd, 1))
info['lane nf 2020'] = summ(nf20); info['lane nf 2022'] = summ(nf22)
src = {'P16': json.loads((B / 'Best 1-Step Nasdaq Skip 2026-12-26/INPUTS-SK_ADD16.json').read_text()),
       'CUR': json.loads((FE / 'INPUTS-NAT_FS_CUR.json').read_text()), 'STD': json.loads((FE / 'INPUTS-NAT_FS_STD.json').read_text())}
for p, s in src.items():
    old = [x for x in s['candidates'] if not (x['cl'] is not None and x['cl'] <= x['op'])]; info[f'{p} dropped zero-length'] = len(s['candidates']) - len(old)
    new = sorted([x for x in old if x['ea'] not in DROP] + (nf20 if p == 'P16' else nf22), key=lambda x: (x['op'], x['ea']))
    for k, cs in (('OLD', old), ('NEW', new)):
        (H / f'INPUTS-{p}_{k}.json').write_text(json.dumps({a: b for a, b in s.items() if a != 'candidates'} | dict(candidates=cs, _note=f'{p}_{k}'), separators=(',', ':')), encoding='utf-8')
        info[f'{p}_{k}'] = summ(cs); print(p, k, info[f'{p}_{k}'], flush=True)
(H / 'STREAMS.json').write_text(json.dumps(info, indent=1)); print(json.dumps({k: v for k, v in info.items() if 'lane' in k or 'zero' in k}))
