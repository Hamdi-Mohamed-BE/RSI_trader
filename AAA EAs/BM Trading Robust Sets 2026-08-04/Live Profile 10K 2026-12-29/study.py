"""Live Profile 10K study (PLAN.md): EA selection on 2020-23, risk schemes, history paths from 2020 and from 2024 ($10k), weekly-block Monte Carlo + STRESS.
-> SELECTION.json, RESULTS.json, curves.npz.  python study.py"""
import gzip, json, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import sim  # noqa: E402
UTC = timezone.utc; D = lambda *a: int(datetime(*a, tzinfo=UTC).timestamp())  # noqa: E731
T0, T24, T1 = D(2020, 1, 1), D(2024, 1, 1), D(2026, 12, 19); MON0 = D(2019, 12, 30); WK = 604800
SCHEMES = ['FIX1', 'FIX2', 'FIX3', 'DDL', 'TIER', 'TIER_DDL']; CAP, DAYSTOP, MAXRISK = 0.09, 0.06, 2500.0; NPATH = 2000; SEED = 20261229
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731


def select(L, S):
    rows = []
    for k, st in S.items():
        d = st['dev_2020_23']
        if d.get('trades', 0) < 60 or d['R'] <= 0 or (d['PF'] or 0) < 1.20 or d['avg_R'] < 0.05: rows.append((k, 'FAIL dev gate', d)); continue
        yrs = [y for y in ('2020', '2021', '2022', '2023') if st['years_n'][y] >= 5]; pos = sum(st['years'][y] > 0 for y in yrs)
        need = 3 if len(yrs) == 4 else len(yrs) - 1
        if len(yrs) < 2 or pos < need: rows.append((k, f'FAIL years {pos}/{len(yrs)}', d)); continue
        rows.append((k, 'PASS', d))
    ok = sorted([r for r in rows if r[1] == 'PASS'], key=lambda r: -(r[2]['R_per_DD'] or 0))
    day = {}
    for k in S:
        s = defaultdict(float)
        for c in L[k]:
            if T0 <= c['op'] < T24: s[int(c['cl'] or c['op']) // 86400] += R(c)
        day[k] = s
    days = sorted({d for k in day for d in day[k]})
    vec = {k: np.array([day[k].get(d, 0.0) for d in days]) for k in day}
    chosen = []; notes = {}
    for k, _, d in ok:
        cor = {j: float(np.corrcoef(vec[k], vec[j])[0, 1]) for j in chosen}
        bad = [j for j, v in cor.items() if v > 0.50]
        if bad: notes[k] = f'SKIP corr {cor[bad[0]]:.2f} with {bad[0]}'; continue
        chosen.append(k); notes[k] = 'CHOSEN'
    n = len(chosen); tier = {k: (0.03 if i < n / 3 else 0.02 if i < 2 * n / 3 else 0.01) for i, k in enumerate(chosen)}
    table = [dict(ea=k, gate=g, decision=notes.get(k, g), dev=d) for k, g, d in rows]
    return chosen, tier, table


def arrays(cands, tier):
    ur = np.array([c['unit_risk'] for c in cands]); net = np.array([c['unit_gross'] + c['unit_commission'] + c['unit_swap'] for c in cands])
    tr = np.array([tier[c['ea']] for c in cands]); return ur, net, tr


def hist(cands, tier, t_start, scheme, record=False, maxrisk=MAXRISK):
    cs = [c for c in cands if c['op'] >= t_start]; ur, net, tr = arrays(cs, tier)
    ev = sim.sort_events(*sim.base_events(cs)[:4])
    out = sim.run(*ev, ur, net, tr, np.zeros(len(cs)), np.zeros(len(cs), np.bool_), SCHEMES.index(scheme), 10000.0, CAP, DAYSTOP, record, maxrisk)
    return cs, out


def mc(cands, tier, weeks, stress, scheme_list, rng_seed):
    rng = np.random.default_rng(rng_seed); base = sim.base_events(cands, mark_step=3); ur, net, tr = arrays(cands, tier)
    wk = np.array([(c['op'] - MON0) // WK for c in cands]); nw = int((T1 - MON0) // WK); by = [np.nonzero(wk == w)[0] for w in range(nw)]
    res = {s: [] for s in scheme_list}
    for p in range(NPATH):
        src = rng.integers(0, nw, weeks); idx = []; sh = []
        for j, w in enumerate(src):
            ii = by[w]; idx.append(ii); sh.append(np.full(len(ii), (j - w) * WK, np.int64))
        idx = np.concatenate(idx); sh = np.concatenate(sh)
        ev = sim.gather(base, idx, sh); n = len(idx)
        drop = (rng.random(n) < 0.10) if stress else np.zeros(n, np.bool_); cost = rng.uniform(0, 0.10, n) if stress else np.zeros(n)
        for s in scheme_list:
            o = sim.run(*ev, ur[idx], net[idx], tr[idx], cost, drop, SCHEMES.index(s), 10000.0, CAP, DAYSTOP, False, MAXRISK)
            res[s].append((o[0], o[1], o[2], o[4]))
    summ = {}
    for s, v in res.items():
        a = np.array(v); fin, dd, mn = a[:, 0], a[:, 1], a[:, 2]
        summ[s] = dict(final_median=round(float(np.median(fin))), final_p5=round(float(np.percentile(fin, 5))), final_p1=round(float(np.percentile(fin, 1))),
                       final_worst=round(float(fin.min())), final_best=round(float(fin.max())), p_below_start=round(float((fin < 10000).mean()), 4),
                       p_half=round(float((mn < 5000).mean()), 4), dd_median=round(float(np.median(dd)), 4), dd_p95=round(float(np.percentile(dd, 95)), 4),
                       dd_p99=round(float(np.percentile(dd, 99)), 4), dd_worst=round(float(dd.max()), 4), low_equity_p5=round(float(np.percentile(mn, 5))),
                       low_equity_worst=round(float(mn.min())), trades_median=int(np.median(a[:, 3])))
    return summ


def main():
    L = json.loads(gzip.open(H / 'lanes.json.gz', 'rt', encoding='utf-8').read()); S = json.loads((H / 'EA_STATS.json').read_text())
    chosen, tier, table = select(L, S)
    (H / 'SELECTION.json').write_text(json.dumps(dict(chosen=chosen, tier=tier, table=table), indent=1))
    print('CHOSEN', chosen, flush=True)
    cands = sorted([c for k in chosen for c in L[k] if T0 <= c['op'] < T1], key=lambda c: c['op'])
    out = dict(chosen=chosen, tier=tier, rules=dict(cap=CAP, daystop=DAYSTOP), history={}, mc={})
    for start, tag in ((T0, 'from_2020'), (T24, 'from_2024')):
        for s in SCHEMES:
            cs, o = hist(cands, tier, start, s)
            out['history'][f'{tag} {s}'] = dict(final=round(o[0]), growth_pct=round((o[0] / 1e4 - 1) * 100, 1), max_eq_dd=round(o[1], 4), low_equity=round(o[2]),
                                                max_bal_dd=round(o[3], 4), trades=o[4], skipped=o[5], max_open_lots=round(o[6], 2))
            print(tag, s, out['history'][f'{tag} {s}'], flush=True)
            cs, o = hist(cands, tier, start, s, maxrisk=1e18)
            out['history'][f'{tag} {s} UNCAPPED'] = dict(final=round(o[0]), max_eq_dd=round(o[1], 4), max_bal_dd=round(o[3], 4), max_open_lots=round(o[6], 2))
    for weeks, tag in ((156, 'w156'), (365, 'w365')):
        for stress in (False, True):
            key = f'{tag} {"STRESS" if stress else "BASE"}'; out['mc'][key] = mc(cands, tier, weeks, stress, SCHEMES, SEED + weeks + stress)
            for s in SCHEMES: print(key, s, out['mc'][key][s], flush=True)
            (H / 'RESULTS.json').write_text(json.dumps(out, indent=1))
    ok = [s for s in SCHEMES if out['mc']['w156 STRESS'][s]['dd_p95'] <= 0.40 and out['mc']['w156 STRESS'][s]['p_below_start'] <= 0.10]
    pick = max(ok, key=lambda s: out['mc']['w156 BASE'][s]['final_median']) if ok else min(
        [s for s in SCHEMES if out['mc']['w156 STRESS'][s]['final_median'] > 1e4] or ['FIX1'], key=lambda s: out['mc']['w156 BASE'][s]['dd_p95'])
    out['pick'] = pick; print('PICK', pick, ok, flush=True)
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__': main()
