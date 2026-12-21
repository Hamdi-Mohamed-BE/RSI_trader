"""Live demo 474786712 (read-only LIVE-474786712.json) vs the sim stream INPUTS-WEEK.json (native backtests of the installed 12-EA package), trade by trade.
Match = same EA, same side, open within 15 min. python compare_live.py <start YYYY-MM-DD> -> printed + COMPARE-<start>.json"""
import json, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
H = Path(__file__).resolve().parent; PR = ZoneInfo('Europe/Prague')
MAG = {862020: 'nasdaq-5m-candle-momentum', 91109001: 'overnight-bias-orb', 3082026: 'ema3', 980908901: 'usdjpy-london-open-momentum', 926400006: 'xau-rsi-vwap',
       930930101: '3-way-gold#930930101', 26120811: 'viewer-ndq-nx', 26120402: 'twin-mom', 26120401: 'twin-mom', 26120301: 'gold-breakout-ql-a', 26120801: 'usdjpy-gotobi',
       86080709: 'orb-volume-profile-volume-confirmed', 26120510: 'relative-strength (removed 12-15)'}
start = datetime(*map(int, (sys.argv[1] if len(sys.argv) > 1 else '2026-12-14').split('-')), tzinfo=PR).timestamp(); end = datetime(2026, 12, 19, tzinfo=PR).timestamp()
L = json.loads((H / 'LIVE-474786712.json').read_text())
pos = defaultdict(list)
for d in L['deals']:
    if d['type'] in (0, 1): pos[d['position_id']].append(d)
live = []
for pid, ds in pos.items():
    ds.sort(key=lambda d: d['time_msc']); o = [d for d in ds if d['entry'] == 0]
    if not o: continue
    o = o[0]; cl = [d for d in ds if d['entry'] in (1, 3)]
    if not (start <= o['time'] < end): continue
    net = sum(d['profit'] + d['commission'] + d['swap'] + d.get('fee', 0) for d in ds)
    live.append(dict(pid=pid, ea=MAG.get(o['magic'], f"magic {o['magic']}"), symbol=o['symbol'], side='Long' if o['type'] == 0 else 'Short', op=o['time'], open_price=o['price'],
                     lots=o['volume'], cl=cl[-1]['time'] if cl else None, close_price=cl[-1]['price'] if cl else None, net=round(net, 2), comment_close=cl[-1]['comment'] if cl else 'OPEN'))
openp = {p['ticket']: p for p in L['positions']}
for x in live:
    if x['cl'] is None and x['pid'] in openp: x['net'] = round(openp[x['pid']]['profit'] + openp[x['pid']]['swap'], 2); x['comment_close'] = 'OPEN now (floating)'
sim = [c for c in json.loads((H / 'INPUTS-WEEK.json').read_text())['candidates'] if start <= c['op'] < end]
used = set(); rows = []
for x in sorted(live, key=lambda x: x['op']):
    m = [c for c in sim if c['ea'] == x['ea'] and c['side'] == x['side'] and abs(c['op'] - x['op']) <= 900 and c['id'] not in used]
    c = m[0] if m else None
    if c: used.add(c['id'])
    rows.append(dict(live=x, sim=c))
for c in sim:
    if c['id'] not in used: rows.append(dict(live=None, sim=c))
f = lambda e: datetime.fromtimestamp(e, PR).strftime('%a %d %H:%M') if e else '-'
out = []
for r in sorted(rows, key=lambda r: (r['live'] or r['sim'])['op']):
    x, c = r['live'], r['sim']
    simR = round((c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk'], 2) if c else None
    liveR = round(x['net'] / (x['lots'] * c['unit_risk']), 2) if (x and c) else None
    row = dict(ea=(x or c)['ea'], side=(x or c)['side'], live_open=f(x['op']) if x else '-', sim_open=f(c['op']) if c else '-',
               live_px=x['open_price'] if x else None, sim_px=c['open_price'] if c else None, live_close=f(x['cl']) if x else '-', sim_close=f(c['cl']) if c else '-',
               live_cpx=x['close_price'] if x else None, sim_cpx=c['close_price'] if c else None, live_net=x['net'] if x else None, live_lots=x['lots'] if x else None,
               live_R=liveR, sim_R=simR, live_exit=x['comment_close'] if x else None, sim_flat_cut=bool(c and c.get('weekend_flat_cut')))
    out.append(row); print(row)
(H / f"COMPARE-{sys.argv[1] if len(sys.argv) > 1 else '2026-12-14'}.json").write_text(json.dumps(out, indent=1))
