"""2026-12-21 owner: "remove all these less then 30R and add the best version on usdjpy breakout and turnaround EA and show me it's new results over the full periode
and throw ftmo sim" (+ "show me all that made less the 50R" = the same five EAs).
Removed (full-period R < 30, Best 1-Step 13 Since 2019 2026-12-15/LANES.json): US100 Selective ORB V3 +10.5R, XAU RSI VWAP +13.6R, 3 Way Gold breakout +14.1R, EMA3 +24.1R,
ORB VP Volume Confirmed +27.0R. Kept (7): Nasdaq 5M, USDJPY London, Overnight Bias ORB, Gold Breakout QL, Morning Momentum, USDJPY Gotobi, Nasdaq Efficiency Breakout.
Added: USDJPY breakout (two versions tested: G7 NYC slot alone at the full per-EA risk, and the merged EA as built = both slots at half risk; lanes from
Best 1-Step USDJPY Merged 2026-12-20, frozen build.lane, weekend flat) and DE40 Turnaround Tuesday (DE40 Turnaround Tuesday Raw 2026-12-21 native G10_MAIN, $10k notional runs).
TT lane (no stop in the rules): 1R = 1% of the entry price per lot (= the raw study's 1R = $100 on $10k notional), so at 0.5% per EA it trades ~0.5x account notional;
nominal sl = entry - 1% is written for the engine only (the backtested rule has NO stop; real losses reached -5.2R). Marks every 5 min from the read-only DE30 M1 export,
USD per point per lot from each trade's own gross / move (EURUSD at the time). A guarded live build would need a stop (the guard refuses positions without SL) - not built.
DE30 engine spec = Exness tester symbol (contract 1, min 0.07, step 0.01, max 300), leverage 15 like UK100.
Profiles: C7 (7 kept), C7TT (+ TT), C7G7TT (+ G7 full + TT), C7MGTT (+ merged half per slot + TT); reference CUR = current 12 (results in Best 1-Step USDJPY Merged 2026-12-20).
Engines: frozen sims.py of Best 1-Step 13 Since 2019 2026-12-15 (FTMO 1-Step guard as installed, $100k, 0.5% per EA, REINSTALL funded, MC 2,000).
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" streams | sims [workers] | table"""
import gzip, importlib.util, json, statistics, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; S13 = B / 'Best 1-Step 13 Since 2019 2026-12-15'; MG = B / 'Best 1-Step USDJPY Merged 2026-12-20'
TTD = B / 'DE40 Turnaround Tuesday Raw 2026-12-21'
DROP = {'us100-selective-orb-v3', 'xau-rsi-vwap', '3-way-gold#930930101', 'ema3', 'orb-volume-profile-volume-confirmed'}
DE_SPEC = dict(contract=1, leverage=15, minimum=0.07, step=0.01, maximum=300)
PROFILES = ('C7', 'C7TT', 'C7G7TT', 'C7MGTT', 'C7G7TTNG', 'C7MGTTNG')
ep = lambda s: int(datetime.fromisoformat(s[:19]).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def tt_lane(W, t0, t1):
    T = sorted(json.loads(gzip.open(TTD / 'native/nw-DE30-G10_MAIN-all/trades.json.gz').read()), key=lambda t: t['open_time'])
    m = np.load(TTD / 'bars/DE30_m1.npy'); bt = m[:, 0].astype(np.int64); bc = m[:, 4]
    vs = [t['gross_profit'] / ((t['close_price'] - t['open_price']) * t['volume']) for t in T if abs(t['close_price'] - t['open_price']) > 20]
    vmed = statistics.median(vs); out = []; st = defaultdict(int)
    for i, t in enumerate(T):
        op, cl = ep(t['open_time']), ep(t['close_time'])
        if not (t0 <= op and cl < t1): st['outside_window'] += 1; continue
        mv = t['close_price'] - t['open_price']; v = t['gross_profit'] / (mv * t['volume']) if abs(mv) > 20 else vmed
        if not (0.5 < v / vmed < 2): v = vmed
        marks = []
        for mm in range(op - op % 300 + 300, cl, 300):
            q = np.searchsorted(bt, mm, 'right') - 1
            if q >= 0: marks.append([mm, float((bc[q] - t['open_price']) * v)])
        c = dict(id=f'turnaround-tuesday-de40|{i}', ea='turnaround-tuesday-de40', symbol='DE30', position_id=i, op=op, cl=cl, side='Long', open_price=t['open_price'],
                 close_price=t['close_price'], sl=round(t['open_price'] * 0.99, 1), tp=0.0, unit_risk=0.01 * t['open_price'] * v, source_volume=t['volume'],
                 entry_unit_cost=0.5 * t['commission'] / t['volume'], unit_gross=t['gross_profit'] / t['volume'], unit_commission=t['commission'] / t['volume'],
                 unit_swap=t['swap'] / t['volume'], marks=marks, end_censored=False, source_forced_close_epoch=None, partial_exits=0)
        cls = W.sym_class('DE30')
        if W.in_flat(op, cls): st['removed_flat'] += 1; continue
        f = W.first_flat(op, cl, cls)
        if f is not None:
            mk = [x for x in marks if x[0] < f]; held = (f - op) / max(cl - op, 1)
            c.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, unit_swap=c['unit_swap'] * held, weekend_flat_cut=True,
                     close_price=t['open_price'] + ((mk[-1][1] / v) if mk else 0.0)); st['cut_flat'] += 1
        out.append(c)
    return out, dict(st)


def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def summary(cs, a=None, b=None):
    x = [c for c in cs if (a is None or c['op'] >= a) and (b is None or c['op'] < b)]
    if not x: return dict(trades=0)
    r = [R(c) for c in x]; first = min(c['op'] for c in x); last = max(c['op'] for c in x); mo = max((last - first) / 86400 / 30.4375, 1)
    eq = pk = dd = 0.0; days = defaultdict(float)
    for c in sorted(x, key=lambda c: c['cl'] or c['op']): eq += R(c); pk = max(pk, eq); dd = max(dd, pk - eq); days[(c['cl'] or c['op']) // 86400] += R(c)
    gl = -sum(v for v in r if v < 0)
    return dict(trades=len(x), per_month=round(len(x) / mo, 1), per_day=round(len(x) / mo / 21.74, 2), total_r=round(sum(r), 1), pf=round(sum(v for v in r if v > 0) / gl, 3) if gl else None,
                win=round(100 * sum(v > 0 for v in r) / len(r), 1), closed_dd_r=round(dd, 1), worst_day_r=round(min(days.values()), 2),
                first=datetime.fromtimestamp(first, timezone.utc).date().isoformat())


def streams():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py')
    base = json.loads((S13 / 'INPUTS-C13S.json').read_text(encoding='utf-8')); t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']
    tt, st = tt_lane(W, t0, t1); print('TT', len(tt), st, round(sum(R(c) for c in tt), 1))
    mg = json.loads((MG / 'INPUTS-NEWF.json').read_text(encoding='utf-8'))['candidates']
    g7 = [c for c in mg if c['ea'] == 'usdjpy-breakout-nyc']; both = [c for c in mg if c['ea'].startswith('usdjpy-breakout-')]
    half = [dict(c, unit_risk=c['unit_risk'] * 2.0) for c in both]
    keep = [c for c in base['candidates'] if c['ea'] not in DROP]
    sets = dict(C7=keep, C7TT=keep + tt, C7G7TT=keep + g7 + tt, C7MGTT=keep + half + tt, CUR=base['candidates'])
    sets.update(C7G7TTNG=sets['C7G7TT'], C7MGTTNG=sets['C7MGTT'])
    info = dict(per_ea={}, profiles={})
    for ea in sorted({c['ea'] for c in sets['C7MGTT'] + g7 + base['candidates']}):
        x = [c for c in base['candidates'] + both + tt if c['ea'] == ea]; info['per_ea'][ea] = summary(x)
    for k, cs in sets.items():
        cs = sorted(cs, key=lambda c: (c['op'], c['ea'])); info['profiles'][k] = dict(all=summary(cs), years={str(y): summary(cs, int(datetime(y, 1, 1, tzinfo=timezone.utc).timestamp()), int(datetime(y + 1, 1, 1, tzinfo=timezone.utc).timestamp())).get('total_r') for y in range(2019, 2027)})
        if k == 'CUR': continue
        d = dict(base, candidates=cs, _note=base['_note'] + f'; 2026-12-21 profile {k} (Best 1-Step Core 7 Plus 2026-12-21/study.py)')
        (H / f'INPUTS-{k}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8'); print(k, len(cs), info['profiles'][k]['all'])
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8')
    for ea, v in info['per_ea'].items(): print(f'{ea:40s}', v)


def job(j):
    kind, name, risk = j; SM = load('s13', S13 / 'sims.py'); SM.H = H; SM.STREAM[name] = name
    g, S, F1 = SM.engines(name); S.CANDIDATES[name]['risks'] = (risk,)
    prev = S.T.splan_for

    def splan_for(window):
        plan = prev(window); plan['risk']['specs'].setdefault('DE30', dict(DE_SPEC)); return plan
    S.T.splan_for = splan_for
    if kind == 'ch': F1.main(name, risk)
    else: g.engines = lambda: (S, F1); g.funded(name, risk, 'REINSTALL')
    return j


JOBS = [(k, p, '0.50') for p in PROFILES if not p.endswith('NG') for k in ('ch', 'fu')] + [('ch', p, '0.50') for p in PROFILES if p.endswith('NG')]


def sims(workers):
    todo = [j for j in JOBS if not (H / (f'F1P-{j[1]}-{j[2]}.json' if j[0] == 'ch' else f'F1F-{j[1]}-{j[2]}-REINSTALL.json')).exists()]
    print('todo', todo, flush=True)
    with ProcessPoolExecutor(workers) as ex:
        for j in ex.map(job, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'streams': streams()
    elif a == 'sims': sims(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
