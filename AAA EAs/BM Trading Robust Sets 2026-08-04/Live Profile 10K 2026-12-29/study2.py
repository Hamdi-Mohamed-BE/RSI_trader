"""Addendum 2 (PLAN.md): per-symbol open-risk cap 3% (SYM3) for every scheme, plus FIX05 reference. Same roster, MC seeds and gate as study.py. -> RESULTS2.json"""
import gzip, json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import sim, study as S  # noqa: E402
SCH = S.SCHEMES + ['FIX05']; SYMS = ['USTEC', 'XAUUSD', 'USDJPY', 'DE30', 'BTCUSD', 'ETHUSD', 'UK100']
VARIANTS = [(s, 1.0) for s in ['FIX05']] + [(s, 0.03) for s in SCH]


def run_one(ev, ur, net, tr, cost, drop, sy, s, symcap, record=False):
    return sim.run(*ev, ur, net, tr, cost, drop, SCH.index(s), 10000.0, S.CAP, S.DAYSTOP, record, S.MAXRISK, sy, symcap)


def symarr(cands): return np.array([SYMS.index(c['symbol']) for c in cands], np.int64)


def hist(cands, tier, t0, s, symcap, record=False):
    cs = [c for c in cands if c['op'] >= t0]; ur, net, tr = S.arrays(cs, tier); ev = sim.sort_events(*sim.base_events(cs)[:4])
    return cs, run_one(ev, ur, net, tr, np.zeros(len(cs)), np.zeros(len(cs), np.bool_), symarr(cs), s, symcap, record)


def mc(cands, tier, weeks, stress, seed):
    rng = np.random.default_rng(seed); base = sim.base_events(cands, mark_step=3); ur, net, tr = S.arrays(cands, tier); sy = symarr(cands)
    wk = np.array([(c['op'] - S.MON0) // S.WK for c in cands]); nw = int((S.T1 - S.MON0) // S.WK); by = [np.nonzero(wk == w)[0] for w in range(nw)]
    res = {v: [] for v in VARIANTS}
    for p in range(S.NPATH):
        src = rng.integers(0, nw, weeks); idx = np.concatenate([by[w] for w in src]); sh = np.concatenate([np.full(len(by[w]), (j - w) * S.WK, np.int64) for j, w in enumerate(src)])
        ev = sim.gather(base, idx, sh); n = len(idx)
        drop = (rng.random(n) < 0.10) if stress else np.zeros(n, np.bool_); cost = rng.uniform(0, 0.10, n) if stress else np.zeros(n)
        for v in VARIANTS:
            o = run_one(ev, ur[idx], net[idx], tr[idx], cost, drop, sy[idx], v[0], v[1]); res[v].append((o[0], o[1], o[2], o[4]))
    out = {}
    for v, x in res.items():
        a = np.array(x); fin, dd, mn = a[:, 0], a[:, 1], a[:, 2]
        out[f'{v[0]}{"_SYM3" if v[1] < 1 else ""}'] = dict(final_median=round(float(np.median(fin))), final_p5=round(float(np.percentile(fin, 5))), final_worst=round(float(fin.min())),
            p_below_start=round(float((fin < 10000).mean()), 4), p_half=round(float((mn < 5000).mean()), 4), dd_median=round(float(np.median(dd)), 4), dd_p95=round(float(np.percentile(dd, 95)), 4),
            dd_worst=round(float(dd.max()), 4), low_equity_p5=round(float(np.percentile(mn, 5))), low_equity_worst=round(float(mn.min())), trades_median=int(np.median(a[:, 3])))
    return out


def main():
    L = json.loads(gzip.open(H / 'lanes.json.gz', 'rt', encoding='utf-8').read()); SEL = json.loads((H / 'SELECTION.json').read_text()); chosen, tier = SEL['chosen'], SEL['tier']
    cands = sorted([c for k in chosen for c in L[k] if S.T0 <= c['op'] < S.T1], key=lambda c: c['op']); out = dict(history={}, mc={})
    for t0, tag in ((S.T0, 'from_2020'), (S.T24, 'from_2024')):
        for s, sc in VARIANTS:
            cs, o = hist(cands, tier, t0, s, sc); k = f'{tag} {s}{"_SYM3" if sc < 1 else ""}'
            out['history'][k] = dict(final=round(o[0]), max_eq_dd=round(o[1], 4), low_equity=round(o[2]), max_bal_dd=round(o[3], 4), trades=o[4], skipped=o[5]); print(k, out['history'][k], flush=True)
    for weeks, stress, key in ((156, False, 'w156 BASE'), (156, True, 'w156 STRESS'), (365, True, 'w365 STRESS')):
        out['mc'][key] = mc(cands, tier, weeks, stress, S.SEED + weeks + stress)
        for k, v in out['mc'][key].items(): print(key, k, v, flush=True)
        (H / 'RESULTS2.json').write_text(json.dumps(out, indent=1))
    st = out['mc']['w156 STRESS']; ok = [k for k in st if k.endswith('_SYM3') and st[k]['dd_p95'] <= 0.40 and st[k]['p_below_start'] <= 0.10]
    ok_any = [k for k in st if st[k]['dd_p95'] <= 0.40 and st[k]['p_below_start'] <= 0.10]
    out['pick'] = max(ok, key=lambda k: out['mc']['w156 BASE'][k]['final_median']) if ok else (max(ok_any, key=lambda k: out['mc']['w156 BASE'][k]['final_median']) if ok_any else None)
    out['passing'] = ok_any; print('PICK', out['pick'], ok_any, flush=True); (H / 'RESULTS2.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__': main()
