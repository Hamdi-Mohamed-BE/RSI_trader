"""2026-12-15 owner: "revert the profile as it was after the first audit" (13 EAs, commit 09ec1a685, DI ON default): copy of Best 1-Step Since 2019 2026-12-15 for that roster.
Best 1-Step stream since 2019 (owner 2026-12-15). One builder for all 19 EAs from the native MT5 reports in native/<key>/ (run.py):
- positions: report Deals table, entry ('in') deals opened FIFO per symbol + side, exit ('out') deals close the oldest open position of the opposite side
  (one EA per run; partial exits stay on the same position); 1R = |fill - order S/L| of the entry order (Orders table) x $ per point per lot.
- $ per point per lot: gross / (price move x lots) of the position's own exits; fallback = the EA's median (USDJPY / UK100 convert to USD that way).
- costs per lot: all deal commissions / swaps of the position divided by the entry volume; entry cost = the entry deal's commission.
- marks: every 5 minutes from the exported Exness M1 bar close (bars/), floating per lot = (close - fill) x side x $/point (bid bars, as the earlier lanes).
- the profile's weekend / holiday flat (Best 1-Step Search 2026-11-11/weekend_flat.py) applied as before.
Outputs INPUTS-C13.json (challenge roster, 12 EAs, no Relative Strength) and INPUTS-F13.json (funded, 13), LANES.json.
Run from AAA EAs/EA store: uv run --with numpy python "<this>" """
import gzip, html, importlib.util, json, re, statistics, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
UTC = timezone.utc
NAME = {'nasdaq-5m-candle-momentum': 'nasdaq-5m-candle-momentum', '3-way-gold': '3-way-gold', 'usdjpy-london-open-momentum': 'usdjpy-london-open-momentum', 'ema3': 'ema3',
        'xau-squeeze-momentum-standard': 'xau-squeeze-momentum-standard', 'xau-rsi-vwap': 'xau-rsi-vwap',
        'orb-volume-profile-volume-confirmed': 'orb-volume-profile-volume-confirmed', 'overnight-bias-orb': 'overnight-bias-orb', 'uk100-monday-dip': 'uk100-monday-dip',
        'gold-breakout-ql': 'gold-breakout-ql-a', 'morning-momentum': 'twin-mom', 'usdjpy-gotobi': 'usdjpy-gotobi', 'nasdaq-efficiency-breakout': 'viewer-ndq-nx',
        'relative-strength': 'rel-strength', 'us100-month-end-flow': 'us100-month-end-flow', 'us100-orb-new-york-m30': 'us100-orb-new-york-m30',
        'dmc-fresh-reaction-us100': 'dmc-fresh-reaction-us100', 'orb-volume-profile': 'orb-volume-profile', 'fomc-gold': 'fomc-gold', 'us100-selective-orb-v3': 'us100-selective-orb-v3'}
FUNDED_ONLY = {'rel-strength'}
WINDOW = ('2019-01-01', '2026-12-15')
T0 = datetime(2018, 12, 31, 23, tzinfo=UTC).timestamp(); T1 = datetime(2026, 12, 14, 23, tzinfo=UTC).timestamp()   # Prague midnights (engine convention)


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def num(x):
    x = x.replace('\xa0', '').replace(' ', '').strip(); return float(x) if x else 0.0


def ts(x): return int(datetime.strptime(x.strip(), '%Y.%m.%d %H:%M:%S').replace(tzinfo=UTC).timestamp())


def tables(d):
    b = gzip.open(next(d.glob('*.htm.gz'))).read(); t = b.decode('utf-16') if b[:2] in (b'\xff\xfe', b'\xfe\xff') else b.decode('utf-8', 'ignore')
    i, j = t.find('>Orders<'), t.find('>Deals<'); assert i > 0 and j > i, d
    cell = lambda r: [html.unescape(re.sub('<[^>]+>', '', c)).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)]  # noqa: E731
    orders = [cell(r) for r in re.findall(r'<tr[^>]*>(.*?)</tr>', t[i:j], re.S)]; deals = [cell(r) for r in re.findall(r'<tr[^>]*>(.*?)</tr>', t[j:], re.S)]
    O = {r[1]: r for r in orders if len(r) == 11 and r[1].isdigit()}
    D = [r for r in deals if len(r) == 13 and r[1].isdigit() and r[4] in ('in', 'out', 'in/out')]
    return O, D


def positions(key):
    d = H / 'native' / key; O, D = tables(d); open_ = defaultdict(list); out = []; st = Counter()
    for r in D:
        t, sym, typ, dr, vol, px, order, com, swap, prof, cmt = ts(r[0]), r[2], r[3], r[4], num(r[5]), num(r[6]), r[7], num(r[8]), num(r[9]), num(r[10]), r[12]
        assert dr != 'in/out', (key, r)
        if dr == 'in':
            sl = num(O[order][6]) if order in O else 0.0; tp = num(O[order][7]) if order in O else 0.0
            p = dict(sym=sym, side=1 if typ == 'buy' else -1, op=t, fill=px, vol=vol, left=vol, sl=sl, tp=tp, com=com, entry_com=com, swap=0.0, gross=0.0, exits=[], cmt=cmt)
            open_[(sym, p['side'])].append(p); out.append(p)
        else:
            side = -1 if typ == 'buy' else 1; q = open_[(sym, side)]; v = vol
            assert q, (key, 'exit without open position', r)
            while v > 1e-9:
                p = q[0]; take = min(v, p['left']); f = take / vol
                p['left'] -= take; p['gross'] += prof * f; p['com'] += com * f; p['swap'] += swap * f; p['exits'].append((t, px, take, prof * f, cmt)); v -= take
                if p['left'] <= 1e-9: q.pop(0)
                if not q and v > 1e-9: raise AssertionError((key, 'exit volume exceeds open volume', r))
    assert not any(open_.values()), (key, 'positions left open after the report end')
    return out


def ppl(p):
    mv = sum(x[2] * (x[1] - p['fill']) * p['side'] for x in p['exits'])
    return p['gross'] / mv if abs(mv) > 1e-9 * p['vol'] and abs(p['gross']) > 0.5 else None


def bars():
    out = {}
    for s in ('XAUUSD', 'USTEC', 'USDJPY', 'UK100'):
        m = np.load(H.parent / 'Best 1-Step Since 2019 2026-12-15' / 'bars' / f'{s}_m1.npy'); out[s] = (m[:, 0].astype(np.int64), m[:, 4])   # same read-only M1 export as the 19-EA study
    return out


def lane(key, W, BR):
    P = positions(key); ea0 = NAME[key]; med = defaultdict(list); st = Counter(); out = []
    for p in P:
        v = ppl(p)
        if v and v > 0: med[p['sym']].append(v)
    med = {s: statistics.median(v) for s, v in med.items()}
    for i, p in enumerate(P):
        ea = ea0 if key != '3-way-gold' else ('3-way-gold#930930100' if 'MOM' in p['cmt'] else '3-way-gold#930930101')
        if not (T0 <= p['op'] < T1): st['outside_window'] += 1; continue
        if p['sl'] <= 0: st['no_initial_stop'] += 1; continue
        v = ppl(p); v = v if v and v > 0 and abs(v / med[p['sym']] - 1) < 0.5 else med[p['sym']]
        cl = max(x[0] for x in p['exits']); bt, bc = BR[p['sym']]; marks = []
        for mm in range(p['op'] - p['op'] % 300 + 300, min(cl, int(T1)), 300):
            q = np.searchsorted(bt, mm, 'right') - 1
            if q >= 0: marks.append([mm, float((bc[q] - p['fill']) * p['side'] * v)])
        c = dict(id=f'{ea}|{i}', ea=ea, symbol=p['sym'], position_id=i, op=p['op'], cl=cl if cl < T1 else None, side='Long' if p['side'] > 0 else 'Short',
                 open_price=p['fill'], close_price=p['exits'][-1][1], sl=p['sl'], tp=p['tp'], unit_risk=abs(p['fill'] - p['sl']) * v, source_volume=p['vol'],
                 entry_unit_cost=p['entry_com'] / p['vol'], unit_gross=p['gross'] / p['vol'], unit_commission=p['com'] / p['vol'], unit_swap=p['swap'] / p['vol'],
                 marks=marks, end_censored=cl >= T1, source_forced_close_epoch=None, partial_exits=len(p['exits']) - 1)
        cls = W.sym_class(p['sym'])
        if W.in_flat(p['op'], cls): st['removed_flat'] += 1; continue
        f = W.first_flat(p['op'], cl, cls)
        if f is not None:
            mk = [x for x in marks if x[0] < f]; held = (f - p['op']) / max(cl - p['op'], 1)
            c.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, unit_swap=c['unit_swap'] * held, weekend_flat_cut=True,   # close price = the price of that mark
                     close_price=p['fill'] + p['side'] * ((mk[-1][1] / v) if mk else 0.0)); st['cut_flat'] += 1
        out.append(c)
    return out, dict(st), med


def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def build(keys=None):
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = bars(); allc = []; info = {}
    for key in (keys or NAME):
        if not (H / 'native' / key / 'trades.json.gz').exists(): print('MISSING', key); continue
        cs, st, med = lane(key, W, BR); allc += cs
        for ea in sorted({c['ea'] for c in cs}):
            x = [c for c in cs if c['ea'] == ea]; r = [R(c) for c in x]; stops = [R(c) for c in x if c['partial_exits'] == 0 and abs(c['close_price'] - c['sl']) <= 0.05 * abs(c['open_price'] - c['sl'])]
            info[ea] = dict(trades=len(x), r=round(sum(r), 1), pf=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3) if any(v < 0 for v in r) else None,
                            win=round(sum(v > 0 for v in r) / len(r), 4), stop_median_r=round(statistics.median(stops), 3) if stops else None, n_stops=len(stops),
                            first=datetime.fromtimestamp(min(c['op'] for c in x), UTC).date().isoformat(), transform=st, usd_per_point=med)
            print(f"{ea:38s} {len(x):5d} R {sum(r):+8.1f} PF {info[ea]['pf']} win {info[ea]['win']:.3f} stop-median {info[ea]['stop_median_r']} first {info[ea]['first']} {st}", flush=True)
    if keys: return
    meta = dict(year_begin_epoch=T0, year_end_exclusive_epoch=T1, window=list(WINDOW), _note='Best 1-Step BEST1STEP-20261215 since 2019 (Best 1-Step Since 2019 2026-12-15/build.py)')
    allc.sort(key=lambda c: (c['op'], c['ea']))
    (H / 'INPUTS-F13.json').write_text(json.dumps(dict(meta, candidates=allc), separators=(',', ':')), encoding='utf-8')
    (H / 'INPUTS-C13.json').write_text(json.dumps(dict(meta, candidates=[c for c in allc if c['ea'] not in FUNDED_ONLY]), separators=(',', ':')), encoding='utf-8')
    (H / 'LANES.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print('stream', len(allc), 'trades')


if __name__ == '__main__': build(sys.argv[1:] or None)
