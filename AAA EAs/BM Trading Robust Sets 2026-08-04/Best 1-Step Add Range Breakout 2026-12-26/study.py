"""2026-12-26 owner: "find the best way to add Range Breakout gold to our current and steady profiles (ideally replace one gold EA, start with RSI VWAP)".
Lane = Range Breakout gold (CRB rebuild, first breakout only, no target, close 18:55 EET; native MT5 Model 1 XAUUSD.exm1 2020-01-01 -> 2026-12-19, `Range Breakout Gold Since 2020 2026-12-26/`,
UTC+2 / UTC+3 runs stitched by US DST). 1R = stop at 1% of price (as the replication study's prop.py); commission $5.50 per lot added (same as the other gold lanes, which carry ~$5.5 / lot);
5-minute marks from the Exness M1 export (Best 1-Step Since 2019 2026-12-15/bars); profile weekend / holiday flat applied. Full 0.5% risk (owner rule).
Pending stop orders of CRB are NOT reserved in the guard model (treated as market entries at the fill) -> slightly optimistic for the guarded rows.
Streams: CUR = installed current 12 (Nasdaq 5M skip; Best 1-Step Nasdaq Skip INPUTS-SK_CUR), STD = Steady 12 (Best Profile Search INPUTS-P3_WD); variants BASE / ADD / SW_<gold EA>.
Engine = Best Profile Search sim.py (installed guard NEW_US2 + Gold Breakout pending reservations), FTMO 1-Step $100k 0.5%, weekday starts 2020-01-01 -> 2025-12-15, payout every 30 d; + 2026 path.
Run from AAA EAs/EA store: uv run --with numpy python "<this>" build | sim [workers] [names...] | table"""
import gzip, importlib.util, json, statistics, sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; BPS = B / 'Best Profile Search 2026-12-25'; RB = B / 'Range Breakout Gold Since 2020 2026-12-26'
SWAP = {'RSI': 'xau-rsi-vwap', 'EMA3': 'ema3', 'OVP': 'orb-volume-profile-volume-confirmed', 'DON': 'donchian-scalper-xau'}
BASES = {'CUR': B / 'Best 1-Step Nasdaq Skip 2026-12-26/INPUTS-SK_CUR.json', 'STD': BPS / 'INPUTS-P3_WD.json'}


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def ep(s): return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())
def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def us_dst(day):
    d = datetime.fromisoformat(day[:10]); y = d.year; m = datetime(y, 3, 1); s2 = m + timedelta(days=(6 - m.weekday()) % 7 + 7); n = datetime(y, 11, 1); s1 = n + timedelta(days=(6 - n.weekday()) % 7)
    return s2 <= d < s1


def lane(t0, t1):
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); x = np.load(B / 'Best 1-Step Since 2019 2026-12-15/bars/XAUUSD_m1.npy'); bt = x[:, 0].astype('int64'); bc = x[:, 4]
    raw = [t for h in (2, 3) for t in json.loads(gzip.open(RB / 'native' / f'CRB_UTC{h}' / 'trades.json.gz').read()) if (h == 3) == us_dst(t['open_time'])]
    out = []; st = Counter(); cls = W.sym_class('XAUUSD')
    for i, t in enumerate(sorted(raw, key=lambda t: t['open_time'])):
        op, cl = ep(t['open_time']), ep(t['close_time'])
        if not (t0 <= op < t1): st['outside'] += 1; continue
        side = 1 if t['side'] == 'Long' else -1; v = t['volume']; ur = t['open_price'] * 0.01 * 100.0; marks = []
        for m in range(op - op % 300 + 300, min(cl, int(t1)), 300):
            k = np.searchsorted(bt, m, 'right') - 1
            if k >= 0: marks.append([m, float((bc[k] - t['open_price']) * side * 100.0)])
        c = dict(id=f'range-breakout-gold|{i}', ea='range-breakout-gold', symbol='XAUUSD', position_id=i, op=op, cl=cl if cl < t1 else None, side=t['side'], open_price=t['open_price'],
                 close_price=t['close_price'], sl=t['open_price'] * (1 - 0.01 * side), tp=0.0, unit_risk=ur, source_volume=v, entry_unit_cost=-5.5, unit_gross=t['gross_profit'] / v,
                 unit_commission=t['commission'] / v - 5.5, unit_swap=t['swap'] / v, marks=marks, end_censored=cl >= t1, source_forced_close_epoch=None, partial_exits=0)
        if W.in_flat(op, cls): st['removed_flat'] += 1; continue
        f = W.first_flat(op, cl, cls)
        if f is not None:
            mk = [m for m in marks if m[0] < f]; c.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, unit_swap=c['unit_swap'] * (f - op) / max(1, cl - op), weekend_flat_cut=True); st['cut_flat'] += 1
        out.append(c)
    return out, dict(st)


def stats(cands, t0, t1):
    day = defaultdict(float); eq = pk = dd = 0.0; r = []
    for c in sorted(cands, key=lambda c: c['cl'] or t1):
        v = R(c); r.append(v); day[datetime.fromtimestamp(c['cl'] or t1 - 1, timezone.utc).date()] += v; eq += v; pk = max(pk, eq); dd = max(dd, pk - eq)
    mo = (t1 - t0) / 86400 / 30.4375
    return dict(trades=len(r), per_month=round(len(r) / mo, 1), R=round(sum(r), 1), PF=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), closed_dd_R=round(dd, 1), worst_day_R=round(min(day.values()), 2))


def build():
    info = {}
    for p, f in BASES.items():
        base = json.loads(f.read_text()); meta = {k: v for k, v in base.items() if k != 'candidates'}; t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']
        L, st = lane(t0, t1); info['lane'] = dict(stats(L, t0, t1), transform=st)
        bd = defaultdict(float); ld = defaultdict(float)
        for c in base['candidates']: bd[datetime.fromtimestamp(c['cl'] or t1 - 1, timezone.utc).date()] += R(c)
        for c in L: ld[datetime.fromtimestamp(c['cl'] or t1 - 1, timezone.utc).date()] += R(c)
        ks = sorted(set(bd) | set(ld)); info[f'{p} daily corr'] = round(statistics.correlation([bd.get(k, 0) for k in ks], [ld.get(k, 0) for k in ks]), 3)
        V = {'BASE': base['candidates'], 'ADD': base['candidates'] + L}
        for s, ea in SWAP.items(): V[f'SW_{s}'] = [c for c in base['candidates'] if c['ea'] != ea] + L
        for v, cs in V.items():
            k = f'{p}_{v}'; cs = sorted(cs, key=lambda c: (c['op'], c['ea'])); (H / f'INPUTS-{k}.json').write_text(json.dumps(dict(meta, candidates=cs, _note=k), separators=(',', ':')), encoding='utf-8')
            info[k] = stats(cs, t0, t1); print(k, info[k], flush=True)
    print('lane', info['lane'], 'corr', info['CUR daily corr'], info['STD daily corr']); (H / 'STREAMS.json').write_text(json.dumps(info, indent=1, default=str), encoding='utf-8')


SIM = F = None


def init(stream):
    global SIM, F
    SIM = load('bps_sim', BPS / 'sim.py'); SIM.S = H; F = SIM.setup(stream, 0, 0)


def one(a):
    d, guard = a; FP = F.FP; DAY = 86400
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; FP.PAYS = []
    t0 = FP.pts(d); ch = FP.phase(100000, guard, t0, False, t0 + 365 * DAY); out = dict(start=d.isoformat(), ch=ch['status'])
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3)); tend = min(tf + 3 * 365 * DAY, FP.pts(FP.END))
    FP.PAYS = []; fu = FP.phase(100000, guard, tf, True, tend); alive_end = fu['t'] if fu['status'] == 'breach' else tend
    out.update(full3y=tf + 3 * 365 * DAY <= FP.pts(FP.END), fu_end=fu['status'], alive_days=round((alive_end - tf) / DAY, 1), pays=[(round((t - tf) / DAY, 1), p) for t, p in FP.PAYS])
    return out


def sim(W, names):
    AD = load('addon', B / 'Best 1-Step Nasdaq Skip 2026-12-26/addon.py'); SM = load('bps_sim0', BPS / 'sim.py')
    starts = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 1)).days)) if d.weekday() < 5]
    for k in names:
        f = H / f'SIM-{k}.json'
        if f.exists(): continue
        with ProcessPoolExecutor(W, initializer=init, initargs=(k,)) as ex: res = list(ex.map(one, [(d, True) for d in starts], chunksize=20))
        AD.H = H; out = dict(guard=SM.summ(res), path2026=AD.path2026(k)); f.write_text(json.dumps(out, indent=1), encoding='utf-8')
        print(k, json.dumps(out['guard']['all starts']), json.dumps({a: (b['challenges'], b['paid'], b['net']) for a, b in out['path2026'].items() if 'guard' in a and 'no' not in a}), flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'build': build()
    elif sys.argv[1] == 'sim': sim(int(sys.argv[2]), sys.argv[3:] or [f'{p}_{v}' for p in BASES for v in ['BASE', 'ADD'] + [f'SW_{s}' for s in SWAP]])
