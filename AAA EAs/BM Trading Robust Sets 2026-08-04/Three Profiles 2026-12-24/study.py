"""2026-12-24 owner: "from all EAs we have build 2 more profiles that are good in a way that when one profile loses the other wins; plan: get as many accounts as possible to funded,
then run them on each profile". Owner answers (AskUserQuestion): each profile on a DIFFERENT prop firm (so shared symbols are allowed; FTMO's cross-account opposite rule does
not bind across firms); REBUILD all 3 profiles from the full EA list; pool = every EA with positive R since 2020; show every metric, the owner judges.
PLAN (frozen before any result, this docstring):
Pool: every profile-format lane we have from 2020-01-01 -> 2026-12-15 (5-minute marks, weekend / holiday flat, 1R = initial stop, costs in): the installed 12 (Donchian build),
  the since-2019 native lanes (3WG momentum + breakout modules, ORB VP, XAU Squeeze, FOMC gold, UK100 Monday dip, DMC Fresh US100, US100 ORB NY M30, US100 Month-End Flow,
  Relative Strength), USDJPY G7 / G8, Turnaround Tuesday DE40 (2 ATR stop) / US100 (2 ATR stop; SMA and every-Monday), NQ box plain / trend / A1 / B2, Larry Williams (stop),
  ETH 30-day trend (long / flat), ATR Candle gold, DAX 5 a.m. box, US500 ONB / NEB. Kept if total R > 0 over the window (owner choice; selected with hindsight).
Families (near-copies of one signal; one family may sit in only ONE profile, at most one member per family per profile): NQ box {plain, A1}, {trend, B2}; USDJPY range {G7, G8};
  TT US100 {SMA, every Monday}; ORB VP {ORB VP, ORB VP VC}; ONB {USTEC, US500}; NEB {USTEC, US500}; TT {DE40, US100}.
Engine (selection): fast FTMO 1-Step first attempt, no guard (Two Uncorrelated Accounts 2026-11-20 challenge(): +10%, best day <= 50%, daily 3% intraday, 10% trailing EOD, locked),
  every EA 0.5% (owner: full risk), day rows per group (Prague days, intraday minimum equity). Horizon 180 days.
Search: partition the pool into profiles A / B / C (+ unused), each >= 3 EAs; local search (move / swap one lane; 40 seeded random restarts) maximising on DEV starts
  (every weekday 2020-01-02 -> 2023-12-19 minus 180 days room): score = E[number of the 3 accounts passed within 90 days] - 2 x P(all 3 breach within 180 days).
Reported (not used for choosing): TEST starts (2023-12-19 -> 2026-06), Monte Carlo 2,000 paths of 28-day blocks over the whole window with the SAME draws for the 3 accounts;
  per profile: stream stats, pass / breach / median days; joint: P(>= 1 / >= 2 / 3 pass within 60 / 90 / 180 d), P(all breach), E[passes]; daily correlation between profiles;
  same-symbol opposite-position overlaps between profiles (matter only if two profiles end up on the same firm). Then (separate step) each profile through the frozen guarded
  FTMO 1-Step challenge + funded engine and the multi-firm no-guard engine so the owner can pick a firm per profile.
Addendum 1 (2026-12-24, before any profile result was seen; only restart 0's dev score had printed): restarts 40 -> 16 for run time (~8 min per restart);
  rows_for vectorised, identical to the loop version (check: max diff 0.0).
Run from AAA EAs/EA store: uv run --with numpy python "<this>" pool | search"""
import itertools, json, sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
sys.path.insert(0, str(B / 'Multi Firm Funded 2026-11-17')); import os; os.environ['VARIANT'] = '_N75'; import sim   # noqa: E402,E401 (Prague midnights)
W0, W1 = '2020-01-01', '2026-12-15'; DEV_END = date(2023, 12, 19); HZ = 180; RISK = 0.005; SEED = 20261224; PATHS = 2000; BLOCK = 28; RESTARTS = 16
SRC = [('Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json', None),
       ('Best 1-Step Since 2019 2026-12-15/INPUTS-F19S.json', {'orb-volume-profile', '3-way-gold#930930100', '3-way-gold#930930101', 'xau-squeeze-momentum-standard', 'fomc-gold',
                                                             'uk100-monday-dip', 'dmc-fresh-reaction-us100', 'us100-orb-new-york-m30', 'us100-month-end-flow'}),
       ('Best 1-Step Add RS Donchian 2026-12-21/INPUTS-CURRS.json', {'rel-strength'}),
       ('Best 1-Step USDJPY Merged 2026-12-20/INPUTS-NEWF.json', {'usdjpy-breakout-daily'}),
       ('Best 1-Step Core 7 Plus Stop 2026-12-22/INPUTS-C8G7TS.json', {'usdjpy-breakout-nyc', 'turnaround-tuesday-de40'}),
       ('Best 1-Step Add NQ Box 2026-12-23/INPUTS-ADD_A.json', {'nq-box-plain'}), ('Best 1-Step Add NQ Box 2026-12-23/INPUTS-ADD_B.json', {'nq-box-trend'}),
       ('Best 1-Step Add NQ Box 2026-12-23/INPUTS-ADD_A1B2.json', {'nq-box-a1', 'nq-box-b2'}), ('Best 1-Step Add Larry Williams 2026-12-23/INPUTS-ADD_LW.json', {'larry-williams-breakout'}),
       ('Best 1-Step Add ETH Trend 2026-12-23/INPUTS-ELF2.json', {'eth-30d-trend'}), ('Best 1-Step Add ATR Candle 2026-12-21/INPUTS-ADD.json', {'atr-candle-breakout-xau'}),
       ('Best 1-Step Add DAX Box 2026-12-23/INPUTS-ADD_DAX.json', {'dax-5am-box'}),
       ('Best 1-Step Add US500 2026-12-23/INPUTS-ADD_SPBOTH.json', {'us500-overnight-bias-orb', 'us500-nasdaq-efficiency-breakout'}),
       ('Best 1-Step Add US100 TT 2026-12-24/INPUTS-ADD_TT.json', {'turnaround-tuesday-us100'}), ('Best 1-Step Add US100 TT 2026-12-24/INPUTS-ADD_TTN.json', {'turnaround-tuesday-us100-every-monday'})]
FAM = [{'nq-box-plain', 'nq-box-a1'}, {'nq-box-trend', 'nq-box-b2'}, {'usdjpy-breakout-nyc', 'usdjpy-breakout-daily'}, {'turnaround-tuesday-us100', 'turnaround-tuesday-us100-every-monday'},
       {'orb-volume-profile', 'orb-volume-profile-volume-confirmed'}, {'overnight-bias-orb', 'us500-overnight-bias-orb'}, {'viewer-ndq-nx', 'us500-nasdaq-efficiency-breakout'},
       {'turnaround-tuesday-de40', 'turnaround-tuesday-us100', 'turnaround-tuesday-us100-every-monday'}]
ep = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp()  # noqa: E731


def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def pool():
    base = json.loads((B / SRC[0][0]).read_text(encoding='utf-8')); t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']; lanes = {}
    for f, keep in SRC:
        d = json.loads((B / f).read_text(encoding='utf-8'))
        for c in d['candidates']:
            ea = c['ea'] if c['ea'].startswith('3-way-gold') else c['ea'].split('#')[0]
            if (keep is None or ea in keep) and t0 <= c['op'] < t1 and (keep is None or ea not in lanes or f == lanes[ea][0]):
                lanes.setdefault(ea, (f, []))[1].append(dict(c, ea=ea))
    out = dict(year_begin_epoch=t0, year_end_exclusive_epoch=t1, window=[W0, W1], lanes={}, dropped={})
    for ea, (f, cs) in sorted(lanes.items()):
        r = [R(c) for c in cs]; tot = sum(r)
        (out['lanes'] if tot > 0 else out['dropped'])[ea] = dict(source=f, trades=len(cs), total_r=round(tot, 1), pf=round(sum(x for x in r if x > 0) / -sum(x for x in r if x < 0), 3))
        if tot > 0: out['lanes'][ea]['candidates'] = cs
    print('kept', len(out['lanes']), 'dropped', {k: v['total_r'] for k, v in out['dropped'].items()})
    for k, v in out['lanes'].items(): print(f"  {k:42s} {v['trades']:5d} {v['total_r']:+8.1f}R PF {v['pf']}")
    (H / 'POOL.json').write_text(json.dumps(out, separators=(',', ':')), encoding='utf-8')


def events(P, mids):
    ev, info = {}, {}
    t1 = P['year_end_exclusive_epoch']
    for ea, L in P['lanes'].items():
        e = ([], [], []); inf = []
        for c in L['candidates']:
            cl = c['cl'] if c['cl'] is not None else t1 - 1; ur = c['unit_risk']; ec = c['entry_unit_cost']; r = R(c); prev = ec / ur
            e[0].append(c['op']); e[1].append(prev); e[2].append(0.0)
            for mk in c['marks']:
                if mk[0] >= cl: break
                v = (mk[1] + ec) / ur; e[0].append(mk[0]); e[1].append(v - prev); e[2].append(0.0); prev = v
            e[0].append(cl); e[1].append(r - prev); e[2].append(r); inf.append((c['symbol'], 1 if c['side'] == 'Long' else -1, c['op'], cl))
        ev[ea] = tuple(np.array(x, dtype=float) for x in e); info[ea] = inf
    return ev, info


def rows_for_slow(group, ev, mids, nd):
    T = np.concatenate([ev[g][0] for g in group]); dE = np.concatenate([ev[g][1] for g in group]); dC = np.concatenate([ev[g][2] for g in group])
    o = np.argsort(T, kind='stable'); T, dE, dC = T[o], dE[o], dC[o]; E = np.cumsum(dE); C = np.cumsum(dC)
    di = np.searchsorted(mids, T, 'right') - 1; starts = np.searchsorted(di, np.arange(nd), 'left'); ends = np.searchsorted(di, np.arange(nd), 'right')
    dc = np.zeros(nd); mn = np.zeros(nd); e_prev = c_prev = 0.0
    for d in range(nd):
        j, k = starts[d], ends[d]
        if k > j: m = min(e_prev, float(E[j:k].min())); e1, c1 = float(E[k - 1]), float(C[k - 1])
        else: m, e1, c1 = e_prev, e_prev, c_prev
        dc[d] = c1 - c_prev; mn[d] = m - c_prev; e_prev, c_prev = e1, c1
    return dc, mn


def rows_for(group, ev, mids, nd):
    """Vectorised rows_for_slow (same numbers; checked by 'check')."""
    T = np.concatenate([ev[g][0] for g in group]); dE = np.concatenate([ev[g][1] for g in group]); dC = np.concatenate([ev[g][2] for g in group])
    o = np.argsort(T, kind='stable'); T, dE, dC = T[o], dE[o], dC[o]; E = np.cumsum(dE); C = np.cumsum(dC)
    di = np.searchsorted(mids, T, 'right') - 1; keep = (di >= 0) & (di < nd); E, C, di = E[keep], C[keep], di[keep]
    ends = np.searchsorted(di, np.arange(nd), 'right'); starts = np.searchsorted(di, np.arange(nd), 'left')
    e_end = np.where(ends > 0, E[np.maximum(ends - 1, 0)], 0.0); c_end = np.where(ends > 0, C[np.maximum(ends - 1, 0)], 0.0)
    e_prev = np.r_[0.0, e_end[:-1]]; c_prev = np.r_[0.0, c_end[:-1]]; has = ends > starts
    dmin = np.full(nd, np.inf)
    if has.any(): dmin[has] = np.minimum.reduceat(E, starts[has])
    mn = np.minimum(e_prev, dmin) - c_prev; dc = c_end - c_prev
    return dc, mn


def challenge(dc, mn, idx, f=RISK):
    P = idx.shape[0]; b = np.ones(P); hwm = np.ones(P); best = np.zeros(P); alive = np.ones(P, bool); pd_ = np.zeros(P, int); bd = np.zeros(P, int)
    for t in range(idx.shape[1]):
        d = idx[:, t]; floor = np.minimum(hwm - 0.10, 1.0); mineq = b + f * mn[d]
        br = alive & ((mineq <= floor + 1e-12) | (b - mineq >= 0.03 - 1e-12)); bd[br] = t + 1; alive &= ~br
        x = f * dc[d]; b = np.where(alive, b + x, b); hwm = np.where(alive, np.maximum(hwm, b), hwm); best = np.where(alive, np.maximum(best, x), best)
        prof = b - 1; ok = alive & (prof >= 0.10 - 1e-12) & (best <= 0.5 * prof + 1e-12); pd_[ok] = t + 1; alive &= ~ok
    return pd_, bd


def joint(res):
    n = len(res[0][0]); out = {}
    for w in (30, 60, 90, 180):
        k = sum(((p > 0) & (p <= w)).astype(int) for p, _ in res)
        out[f'w{w}'] = dict(at_least_1=round(100 * (k >= 1).mean(), 1), at_least_2=round(100 * (k >= 2).mean(), 1), all_3=round(100 * (k >= len(res)).mean(), 1), expected=round(float(k.mean()), 2))
    allbr = np.ones(n, bool)
    for _, br in res: allbr &= br > 0
    out['all_breach'] = round(100 * allbr.mean(), 1)
    out['each'] = [dict(pass_60=round(100 * ((p > 0) & (p <= 60)).mean(), 1), pass_90=round(100 * ((p > 0) & (p <= 90)).mean(), 1), pass_180=round(100 * (p > 0).mean(), 1),
                        breach=round(100 * (br > 0).mean(), 1), median_days=float(np.median(p[p > 0])) if (p > 0).any() else None) for p, br in res]
    return out


def score(j): return j['w90']['expected'] - 2 * j['all_breach'] / 100


def setup():
    P = json.loads((H / 'POOL.json').read_text(encoding='utf-8')); t0, t1 = P['year_begin_epoch'], P['year_end_exclusive_epoch']
    d0 = date.fromisoformat(W0); nd = (date.fromisoformat(W1) - d0).days
    mids = np.array([sim.prague_midnight(d0 + timedelta(days=i)) for i in range(nd + 1)]); assert abs(mids[0] - t0) < 1 and abs(mids[-1] - t1) < 1, (mids[0], t0, mids[-1], t1)
    ev, info = events(P, mids); days = [d0 + timedelta(days=i) for i in range(nd)]
    wk = [i for i, d in enumerate(days) if d.weekday() < 5 and i + HZ <= nd]
    dev = np.array([i for i in wk if days[i] < DEV_END - timedelta(days=HZ)]); test = np.array([i for i in wk if days[i] >= DEV_END])
    rng = np.random.default_rng(SEED); nb = nd // BLOCK; nk = HZ // BLOCK + 1
    mc = np.concatenate([rng.integers(0, nb, size=(PATHS, 1)) * BLOCK + np.arange(BLOCK)[None, :] for _ in range(nk)], axis=1)[:, :HZ]
    win = dict(dev=dev[:, None] + np.arange(HZ)[None, :], test=test[:, None] + np.arange(HZ)[None, :], mc=mc)
    return P, ev, info, mids, nd, win, days


def search():
    P, ev, info, mids, nd, win, days = setup(); eas = sorted(P['lanes']); cache = {}
    def out(group, w='dev'):
        key = (tuple(sorted(group)), w)
        if key not in cache: dc, mn = rows_for(key[0], ev, mids, nd); cache[key] = challenge(dc, mn, win[w])
        return cache[key]
    fam = {e: [i for i, F in enumerate(FAM) if e in F] for e in eas}
    def valid(assign):
        g = defaultdict(list)
        for e, a in assign.items():
            if a >= 0: g[a].append(e)
        if any(len(g[k]) < 3 for k in range(3)): return False
        for i, F in enumerate(FAM):
            prof = {assign[e] for e in F if e in assign and assign[e] >= 0}
            if len(prof) > 1: return False
            for k in prof:
                if sum(1 for e in F if assign.get(e) == k) > 1 and i < 7: return False
        return True
    def sc(assign, w='dev'):
        g = [[e for e in eas if assign[e] == k] for k in range(3)]; j = joint([out(x, w) for x in g]); return score(j), j
    rng = np.random.default_rng(SEED); best_all = None
    for rs in range(RESTARTS):
        while True:
            a = {e: int(rng.integers(-1, 3)) for e in eas}
            if valid(a): break
        cur, _ = sc(a); improved = True
        while improved:
            improved = False; moves = [(e, k) for e in eas for k in (-1, 0, 1, 2) if k != a[e]] + [(e1, e2) for e1, e2 in itertools.combinations(eas, 2) if a[e1] != a[e2]]
            for mv in [moves[i] for i in rng.permutation(len(moves))]:
                b = dict(a)
                if isinstance(mv[1], int): b[mv[0]] = mv[1]
                else: b[mv[0]], b[mv[1]] = a[mv[1]], a[mv[0]]
                if not valid(b): continue
                s, _ = sc(b)
                if s > cur + 1e-9: a, cur, improved = b, s, True; break
        print('restart', rs, round(cur, 4), flush=True)
        if best_all is None or cur > best_all[0]: best_all = (cur, dict(a))
    cur, a = best_all; g = [[e for e in eas if a[e] == k] for k in range(3)]
    # order profiles by dev pass-90 (A = best)
    g.sort(key=lambda x: -((out(x)[0] > 0) & (out(x)[0] <= 90)).mean()); res = dict(dev_score=round(cur, 4), profiles={}, unused=[e for e in eas if a[e] < 0])
    for nm, grp in zip('ABC', g): res['profiles'][nm] = grp
    res['joint'] = {w: joint([out(x, w) for x in g]) for w in win}
    dcs = [rows_for(tuple(sorted(x)), ev, mids, nd)[0] for x in g]
    res['daily_corr'] = {f'{p}{q}': round(float(np.corrcoef(dcs[i], dcs[k])[0, 1]), 3) for (i, p), (k, q) in itertools.combinations(list(enumerate('ABC')), 2)}
    mon = defaultdict(lambda: np.zeros(3))
    for i in range(3):
        for d, v in enumerate(dcs[i]): mon[days[d].strftime('%Y-%m')][i] += v
    M = np.array(list(mon.values())); res['monthly_corr'] = {f'{p}{q}': round(float(np.corrcoef(M[:, i], M[:, k])[0, 1]), 3) for (i, p), (k, q) in itertools.combinations(list(enumerate('ABC')), 2)}
    res['months'] = dict(total=len(M), all_three_negative=int(((M < 0).sum(1) == 3).sum()), at_least_one_positive=int(((M > 0).sum(1) >= 1).sum()), each_negative=[int((M[:, i] < 0).sum()) for i in range(3)])
    opp = {}
    for (i, p), (k, q) in itertools.combinations(list(enumerate('ABC')), 2):
        n = 0
        for ea in g[i]:
            for eb in g[k]:
                for (sa, da, oa, ca) in info[ea]:
                    for (sb, db, ob, cb) in info[eb]:
                        if sa == sb and da != db and oa < cb and ob < ca: n += 1
        opp[f'{p}{q}'] = n
    res['opposite_overlaps'] = opp
    def summ(cs):
        r = np.array([R(c) for c in cs]); mo = (ep(W1) - ep(W0)) / 86400 / 30.4375; daysR = defaultdict(float)
        for c in cs: daysR[int((c['cl'] or c['op']) // 86400)] += R(c)
        eq = np.cumsum([R(c) for c in sorted(cs, key=lambda c: c['cl'] or c['op'])]); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max())
        return dict(trades=len(r), per_month=round(len(r) / mo, 1), per_day=round(len(r) / mo / 21.74, 2), total_r=round(float(r.sum()), 1), pf=round(float(r[r > 0].sum() / -r[r < 0].sum()), 3),
                    win=round(100 * float((r > 0).mean()), 1), closed_dd_r=round(dd, 1), worst_day_r=round(min(daysR.values()), 2))
    res['streams'] = {nm: summ([c for e in grp for c in P['lanes'][e]['candidates']]) for nm, grp in res['profiles'].items()}
    res['symbols'] = {nm: sorted({c['symbol'] for e in grp for c in P['lanes'][e]['candidates']}) for nm, grp in res['profiles'].items()}
    # reference: the installed 12-EA profile alone, same engine
    cur12 = [e for e in eas if e in {c['ea'] for c in json.loads((B / SRC[0][0]).read_text(encoding='utf-8'))['candidates']}]
    res['reference_current_profile'] = {w: joint([out(cur12, w)]) for w in win}
    (H / 'SEARCH.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps({k: v for k, v in res.items() if k != 'joint'}, indent=1)); print(json.dumps(res['joint'], indent=1))
    base = json.loads((B / SRC[0][0]).read_text(encoding='utf-8'))
    for nm, grp in res['profiles'].items():
        cs = sorted([c for e in grp for c in P['lanes'][e]['candidates']], key=lambda c: (c['op'], c['ea']))
        d = {k: v for k, v in base.items() if k != 'candidates'}; d.update(candidates=cs, _note=base['_note'] + f'; Three Profiles 2026-12-24 profile {nm}')
        for n in (f'P{nm}', f'P{nm}NG'): (H / f'INPUTS-{n}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')


def check():
    P, ev, info, mids, nd, win, days = setup(); g = tuple(sorted(P['lanes']))[:9]
    a = rows_for(g, ev, mids, nd); b = rows_for_slow(g, ev, mids, nd); print('max diff', float(np.abs(a[0] - b[0]).max()), float(np.abs(a[1] - b[1]).max()))


if __name__ == '__main__':
    {'pool': pool, 'search': search, 'check': check}[sys.argv[1]]()
