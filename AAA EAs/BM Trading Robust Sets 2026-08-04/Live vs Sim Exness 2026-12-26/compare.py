"""Owner 2026-12-26: live demo 474786712 (Best 1-Step NO GUARD, Exness) from its FIRST trade (2026-11-10) vs the native backtests of the installed package
(Best 1-Step Last Week 2026-12-20/INPUTS-WEEK.json: 12-EA package BEST1STEP-20261215, Model 4, Exness, 2026-11-02 -> 12-18, run before the tester's Christmas session table problem).
Match = same EA, same side, open within 15 min. Manual trades (magic 0) excluded. Live R = live net / (live lots x sim money per 1 lot at the stop) when matched,
else live net / (0.5% of the live balance at the open). Sim R = sim net R per trade. -> COMPARE.json, PER_EA.json"""
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
MAG = {862020: 'nasdaq-5m-candle-momentum', 91109001: 'overnight-bias-orb', 3082026: 'ema3', 980908901: 'usdjpy-london-open-momentum', 926400006: 'xau-rsi-vwap',
       930930101: '3-way-gold#930930101', 26120811: 'viewer-ndq-nx', 26120402: 'twin-mom', 26120401: 'twin-mom', 26120301: 'gold-breakout-ql-a', 26120801: 'usdjpy-gotobi',
       86080709: 'orb-volume-profile-volume-confirmed', 26120510: 'relative-strength (removed 12-15)', 290729: 'asia-breakout (removed 12-11)', 2710262: 'uk100-monday-dip (removed 12-08)'}
NAME = {'nasdaq-5m-candle-momentum': 'Nasdaq 5M', 'overnight-bias-orb': 'Overnight Bias ORB', 'ema3': 'EMA3', 'usdjpy-london-open-momentum': 'USDJPY London', 'xau-rsi-vwap': 'XAU RSI VWAP',
        '3-way-gold#930930101': '3 Way Gold breakout', 'viewer-ndq-nx': 'Nasdaq Efficiency Breakout', 'twin-mom': 'Morning Momentum', 'gold-breakout-ql-a': 'Gold Breakout QL',
        'usdjpy-gotobi': 'USDJPY Gotobi', 'orb-volume-profile-volume-confirmed': 'ORB VP Volume Confirmed'}
START = datetime(2026, 11, 10, tzinfo=timezone.utc).timestamp(); SIM_END = datetime(2026, 12, 19, tzinfo=timezone.utc).timestamp()
L = json.loads((H / 'LIVE-474786712.json').read_text())
deals = sorted(L['deals'], key=lambda d: d['time_msc']); bal = 0.0; baltime = []
for d in deals:
    bal += d['profit'] + d['commission'] + d['swap'] + d.get('fee', 0); baltime.append((d['time'], bal))
def bal_at(t): return max([b for tt, b in baltime if tt <= t] or [100000.0])
pos = defaultdict(list)
for d in deals:
    if d['type'] in (0, 1): pos[d['position_id']].append(d)
live = []
for pid, ds in pos.items():
    o = [d for d in ds if d['entry'] == 0]
    if not o or o[0]['magic'] == 0: continue
    o = o[0]; cl = [d for d in ds if d['entry'] in (1, 3)]
    net = sum(d['profit'] + d['commission'] + d['swap'] + d.get('fee', 0) for d in ds)
    live.append(dict(pid=pid, ea=MAG.get(o['magic'], f"magic {o['magic']}"), side='Long' if o['type'] == 0 else 'Short', op=o['time'], px=o['price'], lots=o['volume'],
                     cl=cl[-1]['time'] if cl else None, cpx=cl[-1]['price'] if cl else None, net=round(net, 2), exit=cl[-1]['comment'] if cl else 'OPEN', bal=bal_at(o['time'] - 1)))
openp = {p['ticket']: p for p in L['positions']}
for x in live:
    if x['cl'] is None and x['pid'] in openp: x['net'] = round(openp[x['pid']]['profit'] + openp[x['pid']]['swap'], 2); x['exit'] = 'OPEN (floating)'
sim = [c for c in json.loads((B / 'Best 1-Step Last Week 2026-12-20/INPUTS-WEEK.json').read_text())['candidates'] if START <= c['op'] < SIM_END]
used = set(); rows = []
for x in sorted(live, key=lambda x: x['op']):
    if x['op'] < START: continue
    m = [c for c in sim if c['ea'] == x['ea'] and c['side'] == x['side'] and abs(c['op'] - x['op']) <= 900 and c['id'] not in used]
    c = m[0] if m else None
    if c: used.add(c['id'])
    rows.append(dict(live=x, sim=c))
for c in sim:
    if c['id'] not in used: rows.append(dict(live=None, sim=c))
srR = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
f = lambda e: datetime.fromtimestamp(e, timezone.utc).strftime('%Y-%m-%d %H:%M') if e else '-'  # noqa: E731
out = []; per = defaultdict(lambda: dict(live_n=0, live_R=0.0, live_net=0.0, sim_n=0, sim_R=0.0, matched=0, same_exit=0, m_live_R=0.0, m_sim_R=0.0, live_only=0, sim_only=0, after_sim_end=0))
for r in sorted(rows, key=lambda r: (r['live'] or r['sim'])['op']):
    x, c = r['live'], r['sim']; ea = (x or c)['ea']; p = per[ea]
    lr = (x['net'] / (x['lots'] * c['unit_risk']) if c else x['net'] / (0.005 * x['bal'])) if x else None
    sr = srR(c) if c else None
    if x: p['live_n'] += 1; p['live_R'] += lr; p['live_net'] += x['net']
    if c: p['sim_n'] += 1; p['sim_R'] += sr
    if x and c:
        p['matched'] += 1; p['m_live_R'] += lr; p['m_sim_R'] += sr
        if x['cl'] and c['cl'] and abs(x['cl'] - c['cl']) <= 120: p['same_exit'] += 1
    elif x and x['op'] >= SIM_END: p['after_sim_end'] += 1
    elif x: p['live_only'] += 1
    else: p['sim_only'] += 1
    out.append(dict(ea=ea, side=(x or c)['side'], live_open=f(x['op']) if x else '-', sim_open=f(c['op']) if c else '-', live_close=f(x['cl']) if x else '-', sim_close=f(c['cl']) if c else '-',
                    live_px=x['px'] if x else None, sim_px=c['open_price'] if c else None, live_R=round(lr, 2) if lr is not None else None, sim_R=round(sr, 2) if sr is not None else None,
                    live_net=x['net'] if x else None, live_exit=x['exit'] if x else None))
(H / 'COMPARE.json').write_text(json.dumps(out, indent=1))
P = {k: {a: round(b, 2) if isinstance(b, float) else b for a, b in v.items()} for k, v in per.items()}
(H / 'PER_EA.json').write_text(json.dumps(P, indent=1))
for k, v in sorted(P.items(), key=lambda kv: -kv[1]['live_n']): print(k, v)
