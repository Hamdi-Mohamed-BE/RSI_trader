"""G11 ATR Candle Breakout Gold: R per trade from the native reports. Positions can overlap, so each exit deal is matched to the open position whose stop / target price is in the
exit comment ("sl X" / "tp X"); any other exit (end of test) closes the oldest. NET R = (price move + commission + swap) / initial stop distance (XAUUSD: 100 oz per lot).
Then the same trades on Dukascopy real ticks (compare.py replay, gross). Run from AAA EAs/EA store: uv run --with numpy python "<this>" """
import importlib.util, json, re, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


C = load('cmp', B / 'MT5 vs Python Ticks 2026-12-21/compare.py'); ST = load('st', H / 'study.py'); b13 = C.b13; rob = ST.robustness


def positions(d):
    O, D = b13.tables(d); op = defaultdict(list); out = []; st = Counter()
    for r in D:
        t, sym, typ, dr, vol, px, order, com, swap, cm = b13.ts(r[0]), r[2], r[3], r[4], b13.num(r[5]), b13.num(r[6]), r[7], b13.num(r[8]), b13.num(r[9]), r[12]
        if dr == 'in':
            p = dict(sym=sym, side=1 if typ == 'buy' else -1, op=t, fill=px, vol=vol, sl=b13.num(O[order][6]), tp=b13.num(O[order][7]), cost=com, exits=[]); assert p['sl'] > 0
            op[p['side']].append(p); out.append(p); continue
        side = -1 if typ == 'buy' else 1; q = op[side]; m = re.search(r'\b(sl|tp)\s+([\d.]+)', cm)
        if m:
            key, lvl = m.group(1), float(m.group(2)); c = [p for p in q if abs(p[key] - lvl) < 0.0015 and abs(p['vol'] - vol) < 1e-9]; assert c, ('unmatched exit', r); p = c[0]; st[key] += 1
        else: c = [p for p in q if abs(p['vol'] - vol) < 1e-9]; p = c[0]; st['other'] += 1
        q.remove(p); p['cost'] += com + swap; p['exits'].append((t, px, vol)); p['why'] = m.group(1) if m else 'other'
    assert not any(op.values()), 'open positions left'; return out, st


def rows(ps):
    x = []
    for p in ps:
        u = abs(p['fill'] - p['sl']); g = p['side'] * (p['exits'][0][1] - p['fill']) / u; c = p['cost'] / (u * 100 * p['vol'])
        x.append(dict(o=datetime.fromtimestamp(p['op'], UTC).isoformat(), c=datetime.fromtimestamp(p['exits'][0][0], UTC).isoformat(), r=g + c, cost_r=abs(c), gross=g))
    return sorted(x, key=lambda r: r['c'])


def main():
    out = {}
    for k in (sys.argv[1:] or ST.V):
        d = H / 'native' / f'nw-XAUUSD-{k}-all'; ps, st = positions(d); x = rows(ps); rv = [r['r'] for r in x]
        ev = sorted([(p['op'], 1) for p in ps] + [(p['exits'][0][0], -1) for p in ps]); n = mx = 0
        for _, s in ev: n += s; mx = max(mx, n)
        hold = sorted((p['exits'][0][0] - p['op']) / 3600 for p in ps); three = rob.three_monte_carlo(rv, runs=1000, seed=20261104)
        out[k] = dict(windows={w: ST.stats(x, *v) for w, v in ST.WINDOWS.items()}, years={y: ST.stats(x, *v).get('total_r') for y, v in ST.YEARS}, gross_r=round(sum(r['gross'] for r in x), 1),
                      costs_r=round(-sum(r['cost_r'] for r in x), 1), exits=dict(st), max_open=mx, hold_h_median=round(hold[len(hold) // 2], 1), hold_h_max=round(hold[-1], 1),
                      equity_dd_relative_pct=ST.buy_hold.relative_equity_dd(d / f'{d.name}.htm.gz'), mc=dict(resample=three['resample']['red_pct'], randomize=three['randomize']['both']['red_pct']),
                      cost_2x=rob.cost_stress(rv, [r['cost_r'] for r in x])['multiples']['2x']['total'])
        if k.endswith('MAIN'):
            rr = [C.replay(p) for p in ps]; ok = [r for r in rr if r and r['py'] is not None]; m = np.array([r['mt5'] for r in ok]); y = np.array([r['py'] for r in ok])
            out[k]['duka'] = dict(compared=len(ok), of=len(ps), mt5_gross=round(float(m.sum()), 1), python_gross=round(float(y.sum()), 1), corr=round(float(np.corrcoef(m, y)[0, 1]), 3),
                                  same_sign_pct=round(100 * float(np.mean(np.sign(m) == np.sign(y))), 1))
        print(k, json.dumps(out[k], indent=0)[:2600], flush=True)
    try: out['buy_hold'] = {x: ST.buy_hold.load(H, 'XAUUSD', 'all')[x] for x in ('return_pct', 'max_dd_pct')}
    except Exception as e: out['buy_hold'] = f'not available: {e}'
    print(out['buy_hold']); (H / ('RESULTS_PARTIAL.json' if sys.argv[1:] else 'RESULTS.json')).write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__': main()
