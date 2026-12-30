"""Addendum B (PLAN.md): FTMO-only test + overfitting checks of the Addendum A fit.
Run from AAA EAs/EA store: uv run --with numpy --with numba --with matplotlib python "<this>" quick|random|graph -> OVERFIT.json, OVERFIT_RANDOM.json, OVERFIT.png"""
import importlib.util, itertools, json, math, sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from statistics import NormalDist
import numpy as np
H = Path(__file__).resolve().parent; UTC = timezone.utc
s = importlib.util.spec_from_file_location('fit', H / 'fit.py'); F = importlib.util.module_from_spec(s); s.loader.exec_module(F)
F.WORLDS['FTMO 2021-26'] = ('../CalyxFTMO2/US100_m1.bin', date(2021, 2, 1), date(2026, 12, 24))
F.WORLDS['SEL 2020-23'] = ('US100_hyb2020_m1.bin', date(2020, 1, 1), date(2024, 1, 1))
F.WORLDS['OUT 2024-26'] = ('US100_hyb2020_m1.bin', date(2024, 1, 1), date(2026, 12, 19))
LEGS = F.LEGS; FIT = json.loads((H / 'FIT.json').read_text())
FITKEYS = [(k[0], k[1], k[2], k[3], float(k[4]), float(k[5])) for k in FIT['fit']['legs']]
ND = NormalDist()


def real_calendar(w):
    fomc = [f for f in F.FOMC if f in w.ix and w.d0 <= f < w.d1]
    fr = {}
    for d in w.alld:
        if d.weekday() == 4 or (d.weekday() == 3 and w.nxt(d) and w.nxt(d).weekday() == 0): fr.setdefault(d.isocalendar()[:2], d)
    weekly = sorted(fr.values()); monthly = []
    for y in range(w.d0.year - 1, w.d1.year + 1):
        for m in range(1, 13):
            d = date(y, m, 1); d += timedelta((4 - d.weekday()) % 7) + timedelta(14)
            if d in w.ix: monthly.append(d)
            elif d - timedelta(1) in w.ix: monthly.append(d - timedelta(1))
    wk = defaultdict(list)
    for d in w.alld: wk[d.isocalendar()[:2]].append(d)
    ks = sorted(wk); mondays = [wk[k][0] for k in ks[1:]]
    e5 = defaultdict(list)
    for i, d in enumerate(w.alld):
        if i < 1 or not w.nxt(d): continue
        n = w.nxt(d); c, pc = w.close[i], w.close[i - 1]
        if n.isocalendar()[:2] != d.isocalendar()[:2]:
            k = ks.index(d.isocalendar()[:2])
            if k and c < w.close[w.ix[wk[ks[k - 1]][-1]]]: e5['week down'].append(d)
        if c < pc: e5['day down'].append(d)
        if c < pc * 0.99: e5['day down >1%'].append(d)
        a_, b_ = w.at(d, 570), w.at(d, 955); i0, i1 = np.searchsorted(w.T, a_), np.searchsorted(w.T, b_); hi, lo = w.Hh[i0:i1].max(), w.Ll[i0:i1].min()
        if hi > lo and (c - lo) / (hi - lo) <= 0.2: e5['bottom 20% of range'].append(d)
    return dict(fomc=fomc, monthly=monthly, weekly=weekly, mondays=mondays, e5=dict(e5))


def random_calendar(w, real, rng):
    days = [d for d in w.days if w.prev(d) and w.nxt(d) and w.prev(w.prev(d))]
    def pick(lst): return lst[int(rng.integers(len(lst)))]
    bym = defaultdict(list); byw = defaultdict(list)
    for d in days: bym[(d.year, d.month)].append(d); byw[d.isocalendar()[:2]].append(d)
    n_f = len(real['fomc']); fomc = sorted(rng.choice(np.array(days, dtype=object), n_f, replace=False).tolist())
    monthly = sorted(pick(v) for v in bym.values()); weekly = sorted(pick(v) for v in byw.values()); mondays = sorted(pick(v) for v in byw.values())
    e5 = {}
    for sg, lst in real['e5'].items():
        n = sum(1 for d in lst if w.d0 <= w.nxt(d) < w.d1); e5[sg] = sorted(rng.choice(np.array(days, dtype=object), min(n, len(days)), replace=False).tolist())
    return dict(fomc=fomc, monthly=monthly, weekly=weekly, mondays=mondays, e5=e5)


def variants(w, cal):
    V = {l: defaultdict(list) for l in LEGS}
    def add(l, k, d0, m0, d1, m1, sd):
        if d0 is None or d1 is None or not (w.d0 <= sd < w.d1): return
        a, b = w.at(d0, m0), w.at(d1, m1)
        if a and b and b > a: V[l][k].append((a, b, sd))
    for f in cal['fomc']:
        p1 = w.prev(f); p2 = w.prev(p1) if p1 else None
        for en, (dd, mm) in {'t-2 15:55': (p2, 955), 't-1 09:30': (p1, 570), 't-1 15:55': (p1, 955)}.items():
            for ex, me in {'t 09:30': 570, 't 13:55': 835}.items(): add(LEGS[0], f'{en} -> {ex}', dd, mm, f, me, f)
    for fq in ('monthly', 'weekly'):
        for x in cal[fq]:
            p, n = w.prev(x), w.nxt(x)
            add(LEGS[1], f'{fq} Thu 15:55 -> Fri 15:55', p, 955, x, 955, x); add(LEGS[1], f'{fq} Fri 09:30 -> 15:55', x, 570, x, 955, x)
            add(LEGS[1], f'{fq} Fri 09:30 -> 12:00', x, 570, x, 720, x); add(LEGS[1], f'{fq} Fri 12:00 -> 15:55', x, 720, x, 955, x)
            if n:
                add(LEGS[2], f'{fq} next 09:30 -> 15:55', n, 570, n, 955, n); add(LEGS[2], f'{fq} next 09:30 -> 12:00', n, 570, n, 720, n)
                add(LEGS[2], f'{fq} 15:55 -> next 09:30', x, 955, n, 570, n); add(LEGS[2], f'{fq} 15:55 -> next 15:55', x, 955, n, 955, n)
    for first in cal['mondays']:
        pl = w.prev(first); ppl = w.prev(pl) if pl else None
        if not ppl: continue
        fri = 1 if w.close[w.ix[pl]] > w.close[w.ix[ppl]] else -1
        for cond in ('any', 'Fri up', 'Fri down'):
            if (cond == 'Fri up' and fri != 1) or (cond == 'Fri down' and fri != -1): continue
            add(LEGS[3], f'{cond} Mon 09:30 -> 15:55', first, 570, first, 955, first); add(LEGS[3], f'{cond} Mon 09:30 -> 12:00', first, 570, first, 720, first)
            add(LEGS[3], f'{cond} Mon 12:00 -> 15:55', first, 720, first, 955, first); add(LEGS[3], f'{cond} Fri 15:55 -> Mon 09:30', pl, 955, first, 570, first)
    for sg, lst in cal['e5'].items():
        for d in lst:
            n = w.nxt(d)
            for hd, m in (('next 09:30', 570), ('next 12:00', 720), ('next 15:55', 955)): add(LEGS[4], f'{sg} -> {hd}', d, 955, n, m, n)
    return V


def keytrades(w, V, k):
    l, tk, dname, fl, tp, sl = k; lst = V[l].get(tk, [])
    if not lst: return np.zeros(0, np.int64), np.zeros(0), np.zeros(0)
    ins = np.array([a for a, b, sd in lst], np.int64); outs = np.array([b for a, b, sd in lst], np.int64); tr = np.array([w.trend(sd) for a, b, sd in lst])
    m = np.ones(len(ins), bool) if fl == 'no filter' else (tr == 1) if fl == 'above SMA200' else (tr == -1)
    R = np.zeros(m.sum()); P = np.zeros(m.sum()); F.sim(w.T, w.O, w.Hh, w.Ll, w.SP, ins[m], outs[m], np.full(m.sum(), 1.0 if dname == 'LONG' else -1.0), tp, sl, R, P)
    return ins[m], R, P


def evaluate(w, cal, keys, years):
    V = variants(w, cal); parts = [keytrades(w, V, k) for k in keys]
    m = F.stats(np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts]), np.concatenate([p[2] for p in parts]), years)
    return m, {k[0]: F.stats(*p, years) for k, p in zip(keys, parts) if len(p[1])}


def select(w, cal, years, keep_sr=False):
    V = variants(w, cal); LT = F.leg_trades(w, V); ny = len(years); best = {}
    for l in LEGS:
        rows = [(k, F.stats(*v, years)) for k, v in LT.items() if k[0] == l]
        rows = [(k, m) for k, m in rows if m and m['trades'] >= 20 and m['PF'] >= 1.3]
        rows.sort(key=lambda x: -F.score(x[1], ny)); best[l] = [k for k, _ in rows[:5]]
    fits, srs = [], []
    for combo in itertools.product(*[[None] + best[l] for l in LEGS]):
        ks = [k for k in combo if k]
        if not ks: continue
        ops = np.concatenate([LT[k][0] for k in ks]); R = np.concatenate([LT[k][1] for k in ks]); P = np.concatenate([LT[k][2] for k in ks]); m = F.stats(ops, R, P, years)
        ok = m['PF'] >= 1.7 and m['win'] >= 68 and m['pos_years'] == ny and m['nq_per_year'] >= 39000
        fits.append((ok, m['RDD'] if ok else F.score(m, ny) + min(m['nq_per_year'] / 39000, 1), ks, m))
        if keep_sr: srs.append((float(R.mean() / R.std(ddof=1)) if len(R) > 2 and R.std() > 0 else 0.0, ks))
    meet = [f for f in fits if f[0]]; top = max(meet if meet else fits, key=lambda f: f[1])
    return dict(n_meet=len(meet), n=len(fits), keys=top[2], stats=top[3], best_meeting=bool(meet)), srs, LT


def dsr(R, srs_all):
    n = len(R); sr = R.mean() / R.std(ddof=1); g3 = float(((R - R.mean()) ** 3).mean() / R.std() ** 3); g4 = float(((R - R.mean()) ** 4).mean() / R.std() ** 4)
    N = len(srs_all); V = float(np.var(srs_all, ddof=1)); g = 0.5772156649
    sr0 = math.sqrt(V) * ((1 - g) * ND.inv_cdf(1 - 1 / N) + g * ND.inv_cdf(1 - 1 / (N * math.e)))
    z = (sr - sr0) * math.sqrt(n - 1) / math.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2)
    return dict(trials=N, sharpe_per_trade=round(float(sr), 4), sr0_expected_max=round(sr0, 4), trial_sr_sd=round(math.sqrt(V), 4), skew=round(g3, 2), kurtosis=round(g4, 2), trades=n, DSR=round(ND.cdf(z), 4))


def neighbours(k, V):
    l, tk, dname, fl, tp, sl = k; out = []
    tps = [0.0, 0.25, 0.5, 1.0]; i = tps.index(tp)
    for j in (i - 1, i + 1):
        if 0 <= j < len(tps): out.append(('TP %s%% -> %s%%' % (tp, tps[j]), (l, tk, dname, fl, tps[j], sl)))
    out.append(('stop %s%% -> %s%%' % (sl, 1.0 - sl), (l, tk, dname, fl, tp, 1.0 - sl)))
    for f2 in ('no filter', 'above SMA200', 'below SMA200'):
        if f2 != fl: out.append((f'filter {fl} -> {f2}', (l, tk, dname, f2, tp, sl)))
    fam = (lambda x: x.split()[0]) if l in (LEGS[1], LEGS[2]) else (lambda x: x.split(' Mon')[0].split(' Fri 15')[0]) if l == LEGS[3] else (lambda x: x.split(' -> ')[0]) if l == LEGS[4] else (lambda x: '')
    for t2 in V[l]:
        if t2 != tk and fam(t2) == fam(tk): out.append((f'time {tk} -> {t2}', (l, t2, dname, fl, tp, sl)))
    return out


def quick():
    out = {}
    wf = F.World('FIT 2020-26'); yrs = list(range(2020, 2027)); calf = real_calendar(wf)
    sel, srs, LT = select(wf, calf, yrs, keep_sr=True)
    out['parity'] = dict(fit_R=FIT['fit']['fit_stats']['R'], reselected_R=sel['stats']['R'], same_keys=[list(map(str, k)) for k in sel['keys']] == FIT['fit']['legs'], n_meet=sel['n_meet'])
    print('PARITY', out['parity'], flush=True)
    R = np.concatenate([LT[k][1] for k in FITKEYS]); out['dsr'] = dsr(R, np.array([s for s, _ in srs])); print('DSR', out['dsr'], flush=True)
    V = variants(wf, calf); base = evaluate(wf, calf, FITKEYS, yrs)[0]; nb = []
    for k in FITKEYS:
        for lab, k2 in neighbours(k, V):
            keys = [k2 if x == k else x for x in FITKEYS]; m = evaluate(wf, calf, keys, yrs)[0]
            nb.append(dict(leg=k[0], change=lab, stats={x: m[x] for x in ('trades', 'R', 'PF', 'win', 'DD', 'pos_years', 'nq_per_year')},
                           meets_all=m['PF'] >= 1.7 and m['win'] >= 68 and m['pos_years'] == 7 and m['nq_per_year'] >= 39000))
        keys = [x for x in FITKEYS if x != k]; m = evaluate(wf, calf, keys, yrs)[0]
        nb.append(dict(leg=k[0], change='leg removed', stats={x: m[x] for x in ('trades', 'R', 'PF', 'win', 'DD', 'pos_years', 'nq_per_year')},
                       meets_all=m['PF'] >= 1.7 and m['win'] >= 68 and m['pos_years'] == 7 and m['nq_per_year'] >= 39000))
    out['neighbours'] = nb; out['neighbours_meeting_all'] = f"{sum(x['meets_all'] for x in nb)}/{len(nb)}"; print('NEIGHBOURS', out['neighbours_meeting_all'], flush=True)
    wm = F.World('FTMO 2021-26'); ym = list(range(2021, 2027)); m, legs = evaluate(wm, real_calendar(wm), FITKEYS, ym); out['ftmo_only'] = dict(total=m, legs=legs)
    m2, _ = evaluate(wf, calf, FITKEYS, yrs); out['fit_reference_2020_26'] = m2; print('FTMO', {x: m[x] for x in ('trades', 'R', 'PF', 'win', 'DD', 'years', 'nq_per_year')}, flush=True)
    ws = F.World('SEL 2020-23'); s2, _, _ = select(ws, real_calendar(ws), [2020, 2021, 2022, 2023]); wo = F.World('OUT 2024-26'); yo = [2024, 2025, 2026]
    mo, lo = evaluate(wo, real_calendar(wo), s2['keys'], yo); mf, _ = evaluate(wo, real_calendar(wo), FITKEYS, yo)
    out['walk_forward'] = dict(selected_on_2020_23=[list(map(str, k)) for k in s2['keys']], in_sample=s2['stats'], n_meet_in_sample=s2['n_meet'], out_2024_26=mo, out_by_leg=lo, full_fit_on_2024_26=mf)
    print('WF in', {x: s2['stats'][x] for x in ('trades', 'R', 'PF', 'win', 'pos_years', 'nq_per_year')}, '\n   out', {x: mo[x] for x in ('trades', 'R', 'PF', 'win', 'pos_years', 'years', 'nq_per_year')}, flush=True)
    (H / 'OVERFIT.json').write_text(json.dumps(out, indent=1, default=str))


def random_ctrl(n=30):
    wf = F.World('FIT 2020-26'); yrs = list(range(2020, 2027)); real = real_calendar(wf); res = []
    for k in range(n):
        rng = np.random.default_rng(20261230 + k); sel, _, _ = select(wf, random_calendar(wf, real, rng), yrs)
        res.append(dict(seed=20261230 + k, n_meet=sel['n_meet'], stats={x: sel['stats'][x] for x in ('trades', 'R', 'PF', 'win', 'DD', 'RDD', 'pos_years', 'nq_per_year')}))
        print('RANDOM', k, res[-1], flush=True)
        (H / 'OVERFIT_RANDOM.json').write_text(json.dumps(dict(real_n_meet=FIT['meeting_all_four'], runs=res), indent=1))


if __name__ == '__main__':
    {'quick': quick, 'random': random_ctrl}[sys.argv[1]]()
