"""2026-12-24 owner: "show me last year blocked signals per EA and why". Installed FTMO 1-Step guard replay (week.py run(guard=True): 0.5% of balance rounded down, min lot if
<= 1.5x, 7 entries / 3 losses a day, 2.5% day latch + reserve, best-day cap +4.5%, open risk 2.5%, symbol 3x, 3 s spacing) on the CURRENT profile stream, 2026-01-01 -> 2026-12-15,
one continuous account (no challenge target, no breach stop, no withdrawals), $100k and $10k. NOT modelled: pending orders in the open-risk sum (Gold Breakout stop pair),
news blackout, weekend-flat closes beyond what the stream already has. Blocked = a signal the EA took in the backtest that the guard would refuse."""
import json, sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
H = Path(__file__).resolve().parent; W = H.parent / 'Best 1-Step Last Week 2026-12-20/week.py'
src = W.read_text(encoding='utf-8')
for a, b in [("    cands = [c for c in json.loads((H / 'INPUTS-WEEK.json').read_text())['candidates'] if A <= c['op'] < Z]", "    cands = [c for c in json.loads(SRCF.read_text())['candidates'] if A <= c['op'] < Z]"),
             ('        if failed: break\n', '')]:
    assert src.count(a) == 1; src = src.replace(a, b)
code = compile(src.split("if __name__ == '__main__':")[0], 'blk', 'exec')
NAMES = {'viewer-ndq-nx': 'Nasdaq Efficiency Breakout', 'nasdaq-5m-candle-momentum': 'Nasdaq 5M', 'overnight-bias-orb': 'Overnight Bias ORB', 'twin-mom': 'Morning Momentum',
         'usdjpy-london-open-momentum': 'USDJPY London', 'usdjpy-gotobi': 'USDJPY Gotobi', 'gold-breakout-ql-a': 'Gold Breakout QL', 'donchian-scalper-xau': 'Gold Donchian',
         'ema3': 'EMA3', 'orb-volume-profile-volume-confirmed': 'ORB VP VC', 'xau-rsi-vwap': 'XAU RSI VWAP', 'us100-selective-orb-v3': 'Selective ORB V3'}
out = {}
for size in (100000, 10000):
    G = dict(__name__='wk', __file__=str(W)); exec(code, G)
    G['A'] = datetime(2026, 1, 1, tzinfo=G['PR']).timestamp(); G['Z'] = datetime(2026, 12, 15, tzinfo=G['PR']).timestamp(); G['SRCF'] = H / 'INPUTS-CUR.json'
    allc = [c for c in json.loads(G['SRCF'].read_text())['candidates'] if G['A'] <= c['op'] < G['Z']]
    r = G['run'](float(size), True); sig = Counter(c['ea'] for c in allc); tk = Counter(t['ea'] for t in r['trades']); bl = defaultdict(Counter)
    for b in r['blocked']: bl[b['ea']][b['why']] += 1
    Rmiss = defaultdict(float); byid = {c['id']: c for c in allc}
    rows = []
    for k in sorted(sig, key=lambda k: -sum(bl[k].values())):
        rows.append(dict(ea=NAMES.get(k, k), signals=sig[k], taken=tk[k], blocked=sum(bl[k].values()), blocked_pct=round(100 * sum(bl[k].values()) / sig[k], 1), why=dict(bl[k].most_common())))
    # R of the blocked signals (what they would have made at full size)
    bR = defaultdict(float)
    for b in r['blocked']:
        c = next((c for c in allc if c['ea'] == b['ea'] and c['op'] == b['t']), None)
        if c: bR[b['ea']] += (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']
    for row, k in zip(rows, sorted(sig, key=lambda k: -sum(bl[k].values()))): row['blocked_R'] = round(bR[k], 1)
    tot = Counter(); [tot.update(x['why']) for x in rows]
    out[size] = dict(rows=rows, totals=dict(signals=sum(sig.values()), taken=len(r['trades']), blocked=len(r['blocked']), why=dict(tot.most_common()), blocked_R=round(sum(bR.values()), 1)))
    print(size, json.dumps(out[size]['totals']));
    for x in rows: print('  ', x)
(H / 'BLOCKED2026.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print('saved')
