"""Event Stack optimisation (PLAN.md). Run from AAA EAs/EA store: uv run --with numpy --with numba --with matplotlib python "<this>" [search|gates|graph]"""
import importlib.util, itertools, json, math, sys
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc
s = importlib.util.spec_from_file_location('raw', B / 'Event Stack Raw 2026-12-30/study.py'); RAW = importlib.util.module_from_spec(s); s.loader.exec_module(RAW)
s = importlib.util.spec_from_file_location('sopt', B / 'Steady Full Optimization 2026-12-30/opt.py'); SO = importlib.util.module_from_spec(s); s.loader.exec_module(SO)
sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline')); import robustness as RB  # noqa: E402
D = lambda *a: int(datetime(*a, tzinfo=UTC).timestamp())
TV, TO = D(2023, 12, 19), D(2024, 12, 19); T0, T1 = D(2020, 1, 1), D(2026, 12, 19)
T, O, Hh, Ll, SP = RAW.T, RAW.O, RAW.a['h'], RAW.a['l'], RAW.SP; SWL, SWS = -7.10, 0.26; NOT = 100000.0
LEGS = ['E1 pre-FOMC', 'E2 expiry day', 'E3 day after expiry', 'E4 Monday', 'E5 weak close']
STATES = ['OFF'] + [f'{d} {t}' for d in ('LONG', 'SHORT') for t in 'abc']
days, at, prev_day, next_day = RAW.days, RAW.at, RAW.prev_day, RAW.next_day


def legs_windows():
    """leg -> timing -> list of (t_in, t_out) epochs"""
    W = {l: {k: [] for k in 'abc'} for l in LEGS}
    def add(l, k, d0, m0, d1, m1):
        if d0 is None or d1 is None: return
        a, b = at(d0, m0), at(d1, m1)
        if a and b and b > a: W[l][k].append((a, b))
    for f in RAW.FOMC:
        if f in RAW.idx and prev_day(f):
            p = prev_day(f); add(LEGS[0], 'a', p, 955, f, 835); add(LEGS[0], 'b', p, 955, f, 570); add(LEGS[0], 'c', f, 570, f, 835)
    for x in RAW.opex_days():
        p, n = prev_day(x), next_day(x)
        add(LEGS[1], 'a', p, 955, x, 955); add(LEGS[1], 'b', x, 570, x, 955); add(LEGS[1], 'c', p, 955, x, 570)
        add(LEGS[2], 'a', n, 570, n, 955); add(LEGS[2], 'b', x, 955, n, 570); add(LEGS[2], 'c', x, 955, n, 955)
    wk = defaultdict(list)
    for d in days: wk[d.isocalendar()[:2]].append(d)
    weeks = sorted(wk)
    for i, k in enumerate(weeks):
        first, last = wk[k][0], wk[k][-1]
        add(LEGS[3], 'a', first, 570, first, 955); add(LEGS[3], 'c', first, 570, first, 720)
        if i:
            pl = wk[weeks[i - 1]][-1]; add(LEGS[3], 'b', pl, 955, first, 570)
            c0, c1 = O[np.searchsorted(T, at(pl, 955))], O[np.searchsorted(T, at(last, 955))]
            if c1 < c0: add(LEGS[4], 'a', last, 955, next_day(last), 955); add(LEGS[4], 'b', last, 955, next_day(last), 570)
    for d in days:                                   # E5 c: close in the bottom 20% of the day's 09:30-15:55 range
        a, b = at(d, 570), at(d, 955)
        i0, i1 = np.searchsorted(T, a), np.searchsorted(T, b); hi, lo = Hh[i0:i1].max(), Ll[i0:i1].min()
        if hi > lo and (O[i1] - lo) / (hi - lo) <= 0.20: add(LEGS[4], 'c', d, 955, next_day(d), 955)
    return W


def nights(a, b):
    n = 0
    for dd in range(a // 86400, b // 86400):
        wd = (dd + 3) % 7; n += 3 if wd == 4 else 1 if wd <= 3 else 0
    return n


def plain(win, side):
    """no stop / target: list of dict(op, cl, R)"""
    out = []
    for a, b in win:
        i0, i1 = np.searchsorted(T, a), np.searchsorted(T, b)
        e = O[i0] + (SP[i0] if side > 0 else 0.0); x = O[i1] + (SP[i1] if side < 0 else 0.0); lots = NOT / e
        pnl = (x - e) * side * lots + (SWL if side > 0 else SWS) * lots * nights(a, b)
        out.append(dict(op=int(a), cl=int(b), R=pnl / (0.01 * NOT), cost=(SP[i0] + SP[i1]) * lots / (0.01 * NOT)))
    return out


def per(ts, a, b):
    r = np.array([t['R'] for t in ts if a <= t['op'] < b]); return r


def metr(r_by_trade, daily):
    r = r_by_trade; e = np.cumsum(daily); dd = float(np.max(np.maximum.accumulate(np.r_[0, e])[1:] - e)) if len(e) else 0.0
    gl = -r[r < 0].sum(); tot = float(r.sum())
    return dict(trades=int(len(r)), R=round(tot, 2), PF=round(float(r[r > 0].sum() / gl), 3) if gl > 0 else 99.0, DD=round(dd, 2), RDD=round(tot / dd, 3) if dd > 0 else 99.0,
                win=round(100 * float((r > 0).mean()), 1) if len(r) else 0.0)


DAYIDX = {d: i for i, d in enumerate(days)}
def day_i(t): return DAYIDX.get(datetime.fromtimestamp(t, UTC).date(), None)
PERIODS = dict(dev=(T0, TV), val=(TV, TO), oos=(TO, T1), all=(T0, T1))
MONTHS = {k: (b - a) / 86400 / 30.4375 for k, (a, b) in PERIODS.items()}


PRE = {}


def precompute(LT):
    for l in LEGS:
        for st, ts in LT[l].items():
            for pk, (a, b) in PERIODS.items():
                dl = np.zeros(len(days)); r = np.array([t['R'] for t in ts if a <= t['op'] < b])
                for t in ts:
                    if a <= t['op'] < b:
                        i = day_i(t['cl'])
                        if i is not None: dl[i] += t['R']
                PRE[(l, st, pk)] = (dl, float(r[r > 0].sum()) if len(r) else 0.0, float(-r[r < 0].sum()) if len(r) else 0.0, len(r), int((r > 0).sum()))


def combo_metrics(combo, LT=None):
    out = {}
    for pk in PERIODS:
        dl = np.zeros(len(days)); gw = gl = 0.0; n = w = 0
        for leg, st in zip(LEGS, combo):
            if st == 'OFF': continue
            x = PRE[(leg, st, pk)]; dl += x[0]; gw += x[1]; gl += x[2]; n += x[3]; w += x[4]
        e = np.cumsum(dl); dd = float(np.max(np.maximum.accumulate(np.r_[0, e])[1:] - e)); tot = gw - gl
        out[pk] = dict(trades=n, R=round(tot, 2), PF=round(gw / gl, 3) if gl > 0 else 99.0, DD=round(dd, 2), RDD=round(tot / dd, 3) if dd > 0 else 99.0,
                       win=round(100 * w / n, 1) if n else 0.0, per_month=round(n / MONTHS[pk], 2))
    return out


def neighbours_A(c):
    out = []
    for i, st in enumerate(c):
        alts = []
        if st == 'OFF': alts = [f'{d} a' for d in ('LONG', 'SHORT')]
        else:
            d, t = st.split(); alts = ['OFF', f"{'SHORT' if d == 'LONG' else 'LONG'} {t}"] + [f'{d} {x}' for x in 'abc' if x != t]
        for alt in alts: x = list(c); x[i] = alt; out.append(tuple(x))
    return out


def scorer(rows, minpm=2.0):
    el = [k for k, m in rows.items() if m['per_month'] >= minpm and m['PF'] >= 1.10 and m['R'] > 0]
    pf = sorted(el, key=lambda k: rows[k]['PF']); rd = sorted(el, key=lambda k: rows[k]['RDD'])
    return {k: (pf.index(k) + rd.index(k)) / 2 for k in el}


# ---------- pass B engine
import numba as nb  # noqa: E402


@nb.njit(cache=True)
def exits(bt, bo, bh, bl, bsp, datr, h1atr, ins, outs, side, smode, sval, tgt, be, trail, start, swl, sws, notional, R, C):
    nb_ = len(bt)
    for j in range(len(ins)):
        i0 = np.searchsorted(bt, ins[j]); i1 = np.searchsorted(bt, outs[j]); s = side[j]
        f = bo[i0] + (bsp[i0] if s > 0 else 0.0); lots = notional / f
        if smode == 0: sd = 0.0
        elif smode == 1: sd = sval / 100.0 * f
        else: sd = sval * datr[i0]
        unit = sd if sd > 0 else 0.01 * f
        stop = f - s * sd if sd > 0 else (-1e18 if s > 0 else 1e18)
        tp = f + s * tgt * unit if tgt > 0 else 0.0
        best = f; px = 0.0; xt = 0
        for k in range(i0, i1 + 1):
            sp = bsp[k]
            if k == i1: px = bo[k] + (sp if s < 0 else 0.0); xt = bt[k]; break
            if s > 0: o, h, l = bo[k], bh[k], bl[k]
            else: o, h, l = bo[k] + sp, bh[k] + sp, bl[k] + sp
            if k > i0:
                if (s > 0 and o <= stop) or (s < 0 and o >= stop): px = o; xt = bt[k]; break
                if tp > 0 and ((s > 0 and o >= tp) or (s < 0 and o <= tp)): px = o; xt = bt[k]; break
            if (s > 0 and l <= stop) or (s < 0 and h >= stop): px = stop; xt = bt[k] + 59; break
            if tp > 0 and ((s > 0 and h >= tp) or (s < 0 and l <= tp)): px = tp; xt = bt[k] + 59; break
            if s > 0 and h > best: best = h
            if s < 0 and l < best: best = l
            fav = (best - f) * s
            if be > 0 and fav >= be * unit:
                if s > 0 and stop < f: stop = f
                if s < 0 and stop > f: stop = f
            if trail > 0 and fav >= start * unit:
                if trail == 1: c = best - s * unit
                else: c = best - s * 3.0 * h1atr[k]
                if s > 0 and c > stop and c < bl[k]: stop = c
                if s < 0 and c < stop and c > bh[k] + sp: stop = c
        n = 0
        for dd in range(ins[j] // 86400, xt // 86400):
            wd = (dd + 3) % 7
            if wd == 4: n += 3
            elif wd <= 3: n += 1
        pnl = (px - f) * s * lots + (swl if s > 0 else sws) * lots * n
        R[j] = pnl / (unit * lots); C[j] = (bsp[i0] + bsp[i1]) * lots / (unit * lots)


STOPS = [(0, 0.0), (1, 0.5), (1, 1.0), (1, 1.5), (1, 2.0), (2, 0.5), (2, 1.0)]; TGTS = [0.0, 0.5, 1.0, 1.5, 2.0, 3.0]; BES = [0.0, 0.5]
TRAILS = [(0, 0.0), (1, 0.5), (1, 1.0), (2, 0.0)]
BCFG = list(itertools.product(range(len(STOPS)), range(len(TGTS)), range(len(BES)), range(len(TRAILS))))


def blabel(c):
    st, tg, be, tr = STOPS[c[0]], TGTS[c[1]], BES[c[2]], TRAILS[c[3]]
    s = 'no stop' if st[0] == 0 else f'stop {st[1]}%' if st[0] == 1 else f'stop {st[1]}xdATR'
    t = 'no target' if not tg else f'target {tg}R'; b = 'BE off' if not be else 'BE +0.5R'
    r = 'no trail' if tr[0] == 0 else f'trail 1R from +{tr[1]}R' if tr[0] == 1 else 'chandelier 3xH1ATR'
    return f'{s} | {t} | {b} | {r}'


def combo_trades(combo, W):
    ins, outs, side, leg = [], [], [], []
    for l, st in zip(LEGS, combo):
        if st == 'OFF': continue
        d, t = st.split()
        for a, b in W[l][t]: ins.append(a); outs.append(b); side.append(1.0 if d == 'LONG' else -1.0); leg.append(l)
    o = np.argsort(ins); return np.array(ins, np.int64)[o], np.array(outs, np.int64)[o], np.array(side)[o], np.array(leg)[o]


def run_exits(combo, W, bc, IND):
    ins, outs, side, leg = combo_trades(combo, W); R = np.zeros(len(ins)); C = np.zeros(len(ins)); st, tg, be, tr = STOPS[bc[0]], TGTS[bc[1]], BES[bc[2]], TRAILS[bc[3]]
    exits(T, O, Hh, Ll, SP, IND['datr'], IND['h1atr'], ins, outs, side, st[0], st[1], tg, be, tr[0], tr[1], SWL, SWS, NOT, R, C)
    return ins, outs, R, C, leg


def metrics_from(ins, outs, R):
    out = {}
    for pk, (a, b) in PERIODS.items():
        m = (ins >= a) & (ins < b); dl = np.zeros(len(days))
        for t, r in zip(outs[m], R[m]):
            i = day_i(int(t))
            if i is not None: dl[i] += r
        out[pk] = metr(R[m], dl); out[pk]['per_month'] = round(out[pk]['trades'] / MONTHS[pk], 2)
    return out


def search():
    W = legs_windows(); LT = {l: {} for l in LEGS}
    for l in LEGS:
        for st in STATES[1:]:
            d, t = st.split(); LT[l][st] = plain(W[l][t], 1 if d == 'LONG' else -1)
    info = {l: {t: len(W[l][t]) for t in 'abc'} for l in LEGS}; print('windows', info, flush=True)
    precompute(LT); raw = tuple(['LONG a'] * 5); rawm = combo_metrics(raw, LT); print('RAW', rawm, flush=True)
    combos = [c for c in itertools.product(STATES, repeat=5) if any(x != 'OFF' for x in c)]
    rows = {}
    for n, c in enumerate(combos):
        rows[c] = combo_metrics(c, LT)
        if n % 2000 == 0: print('A', n, len(combos), flush=True)
    dev = {c: m['dev'] for c, m in rows.items()}; rk = scorer(dev); ranked = sorted(rk, key=lambda c: -rk[c]); fins = []
    for c in ranked:
        nbs = [x for x in neighbours_A(c) if x in rows]; pr = [rows[x]['dev']['R'] > 0 for x in nbs]; pfs = [rows[x]['dev']['PF'] for x in nbs]
        if nbs and np.mean(pr) >= 0.70 and np.median(pfs) >= 1.05: fins.append((c, round(float(np.mean(pr)), 2)))
        if len(fins) == 3: break
    IND = SO.indicators(RAW.a); out = dict(raw=rawm, windows=info, combos=len(combos), eligible=len(rk), top10=[dict(combo=list(c), m=rows[c]) for c in ranked[:10]], finalists=[])
    for c, pl in fins:
        bres = {}
        for bc in BCFG:
            ins, outs, R, C, leg = run_exits(c, W, bc, IND); bres[bc] = metrics_from(ins, outs, R)
        brk = scorer({k: v['dev'] for k, v in bres.items()}); bb = sorted(brk, key=lambda k: -brk[k]); best = None
        for bc in bb:
            nb_ = [x for x in BCFG if sum(1 for i in range(4) if x[i] != bc[i]) == 1 and all(abs(x[i] - bc[i]) <= 1 for i in range(4))]
            pr = [bres[x]['dev']['R'] > 0 for x in nb_]; pfs = [bres[x]['dev']['PF'] for x in nb_]
            if nb_ and np.mean(pr) >= 0.70 and np.median(pfs) >= 1.05: best = bc; break
        base = (0, 0, 0, 0)
        for bc in ([base] + ([best] if best and best != base else [])):
            m = bres[bc]; out['finalists'].append(dict(combo=list(c), plateau=pl, exits=blabel(bc), bcfg=list(bc), dev=m['dev'], val=m['val'], oos=m['oos'], all=m['all']))
        print('FIN', c, 'plateau', pl, 'best exits', best and blabel(best), flush=True)
    good = [f for f in out['finalists'] if f['val']['R'] > 0 and f['val']['RDD'] > rawm['val']['RDD']]
    pick = max(good, key=lambda f: f['val']['RDD']) if good else None
    out['pick'] = pick; out['verdict'] = 'IMPROVED_AT_VALIDATION' if pick else 'NO_IMPROVEMENT_AT_VALIDATION'
    # walk-forward ledgers over all eligible pass-A combinations (pre-OOS)
    top = ranked[:600]; led = {}
    for c in top:
        ts = []
        for l, st in zip(LEGS, c):
            if st != 'OFF': ts += [(t['op'], t['R']) for t in LT[l][st] if t['op'] < TO]
        led[c] = sorted(ts)
    cset = set(top); nbs = {c: [x for x in neighbours_A(c) if x in cset] for c in top}
    out['walk_forward'] = RB.walk_forward(led, nbs, RB.rolling_folds(T0, TO, 1095, 365))
    if pick:
        ins, outs, R, C, leg = run_exits(tuple(pick['combo']), W, tuple(pick['bcfg']), IND); mc = RB.three_monte_carlo(list(R))
        out['mc'] = dict(resample_red=mc['resample']['red_pct'], randomize_red=mc['randomize']['both']['red_pct']); out['cost'] = RB.cost_stress(list(R), list(C))
        np.savez(H / 'PICK.npz', ins=ins, outs=outs, R=R, leg=leg)
    ins, outs, R, C, leg = run_exits(raw, W, (0, 0, 0, 0), IND); np.savez(H / 'RAWSTACK.npz', ins=ins, outs=outs, R=R, leg=leg)
    for i, f in enumerate(out['finalists']):
        ins, outs, R, C, leg = run_exits(tuple(f['combo']), W, tuple(f['bcfg']), IND); np.savez(H / f'FIN{i}.npz', ins=ins, outs=outs, R=R, leg=leg)
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1, default=str))
    print('VERDICT', out['verdict'], 'pick', pick and (pick['combo'], pick['exits']), 'WF', out['walk_forward']['verdict'], out['walk_forward']['blind']['p_value'], flush=True)


if __name__ == '__main__': search()
