"""Build the profile streams of PLAN.md into this folder (INPUTS-*.json, gitignored)."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
SRC = {'STD': B / 'Current vs Steady 2026-12-30/INPUTS-S20_STDNAS.json', 'PA': B / 'Three Profiles 2026-12-24/INPUTS-PANG.json', 'PB': B / 'Three Profiles 2026-12-24/INPUTS-PBNG.json'}
NDX = {'nasdaq-5m-candle-momentum', 'viewer-ndq-nx', 'overnight-bias-orb', 'twin-mom', 'nq-box-b2', 'orb-volume-profile-volume-confirmed', 'us100-selective-orb-v3'}
def noopp(c, t1):
    keep, live = [], []
    for x in sorted(c, key=lambda x: x['op']):
        live = [y for y in live if (y['cl'] or t1) > x['op']]
        if any(y['symbol'] == x['symbol'] and y['side'] != x['side'] for y in live): continue
        keep.append(x); live.append(x)
    return keep
def swing(c):
    out = []
    for x in c:
        if x['symbol'] in ('XAUUSD', 'USDJPY'): x = dict(x, unit_commission=-10.0)
        out.append(x)
    return out
def write(name, base, cand, note):
    d = dict(base); d['candidates'] = sorted(cand, key=lambda x: x['op']); d['_note'] = note; (H / f'INPUTS-{name}.json').write_text(json.dumps(d, separators=(',', ':'))); return len(cand)
for k, f in SRC.items():
    d = json.loads(f.read_text()); t1 = d['year_end_exclusive_epoch']; c = [x for x in d['candidates'] if (x['cl'] or t1) > x['op']]
    sets = {k: c}
    if k == 'STD': sets.update(NDX=[x for x in c if x['ea'] in NDX], GJB=[x for x in c if x['ea'] not in NDX])
    for n, cc in sets.items():
        no = noopp(cc, t1)
        print(n, write(n, d, cc, f'{n} (Prop Firm Combos streams.py)'), write(n + '_NO', d, no, f'{n} + in-account no-opposite'), write(n + '_FP', d, swing(no), f'{n} + no-opposite + FundingPips Swing $10/lot XAU/JPY'))
