"""Per-firm stats for Steady at $25k (first attempt only, no rebuy): challenge pass <= 60 / 180 / 365 d, lost, median days; first funded account over 12 months:
lost, payouts, first payout day, average payout. Starts every 3rd day 2020-01-02 -> 2023-12-29 (in-sample) and 2024-01-01 -> 2025-12-14 (unseen). -> STATS_25.json"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import ftmo1_25 as ftmo1
D0 = date(2020, 1, 1)
def starts(a, b): return [a + timedelta(days=i) for i in range(0, (b - a).days, 3)]
SETS = {'2020-23': starts(date(2020, 1, 2), date(2023, 12, 30)), '2024-25': starts(date(2024, 1, 1), date(2025, 12, 14))}
def f1(start):
    FP = ftmo1.F.FP; t = FP.pts(start); END = FP.pts(FP.END); ch = FP.phase(ftmo1.SIZE, True, t, False, min(FP.pts(start + timedelta(days=365)), END))
    r = dict(status=ch['status'], days=(FP.pday(ch['t']) - start).days if ch['status'] in ('passed', 'breach') else None)
    if ch['status'] == 'passed':
        tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(ftmo1.SIZE, True, tf, True, min(FP.pts(FP.pday(tf) + timedelta(days=365)), END))
        r.update(f_lost=fu['status'] == 'breach', pays=[((FP.pday(x) - FP.pday(tf)).days, p) for x, p in FP.PAYS])
    return r
def summ(rs, size):
    n = len(rs); P = [r for r in rs if r['status'] == 'passed']; d = [r['days'] for r in P]
    pays = [p for r in P for _, p in r['pays']]; fp = [r['pays'][0][0] for r in P if r['pays']]
    return dict(n=n, pass60=round(100 * sum(x <= 60 for x in d) / n, 1), pass180=round(100 * sum(x <= 180 for x in d) / n, 1), pass365=round(100 * len(P) / n, 1),
                lost=round(100 * sum(r['status'] == 'breach' for r in rs) / n, 1), median_days=float(np.median(d)) if d else None,
                f_lost12=round(100 * sum(r['f_lost'] for r in P) / max(1, len(P)), 1), payouts12=round(len(pays) / max(1, len(P)), 2),
                paid12=round(sum(pays) / max(1, len(P))), avg_payout=round(float(np.mean(pays))) if pays else 0, first_payout_day=float(np.median(fp)) if fp else None)
if __name__ == '__main__':
    out = {}
    with ProcessPoolExecutor(8, initializer=ftmo1.init, initargs=('STD_NO',)) as ex:
        for k, ss in SETS.items(): out[f'F1S|{k}'] = summ(list(ex.map(f1, ss, chunksize=8)), 25000); print('F1S', k, out[f'F1S|{k}'], flush=True)
    _s = importlib.util.spec_from_file_location('c25', H / 'common25.py'); CM = importlib.util.module_from_spec(_s); _s.loader.exec_module(CM)
    from firm_engine import load, run, MAXP
    S = json.loads((H / 'SEARCH.json').read_text())
    for firm in CM.FIRMS:
        key = f'STD|{firm}'; E = load(CM.stream('STD', firm)); first = np.searchsorted(E['day'], np.arange(E['nd'] + 1)); A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr'])
        pc = np.array(S[key]['challenge_pick']['p'], float); pf = np.array(S[key]['funded_pick']['p'], float); size = CM.FIRMS[firm]['size']
        for k, ss in SETS.items():
            rs = []
            for st in ss:
                s = (st - D0).days; op = np.zeros((MAXP, 2)); u, d = run(*A, first[s], s, min(365, E['nd'] - s), 0, pc, op)
                r = dict(status={1: 'passed', 2: 'breach'}.get(int(u), 'open'), days=int(d) if u in (1, 2) else None)
                if u == 1:
                    tf = s + int(d) - 1 + 3; h = min(365, E['nd'] - tf); op = np.zeros((MAXP, 2)); uu, v = run(*A, first[tf], tf, h, 1, pf, op)
                    r.update(f_lost=uu < -1, pays=[(int(op[q, 0]), float(op[q, 1] * size)) for q in range(v)])
                rs.append(r)
            out[f'{firm}|{k}'] = summ(rs, size); print(firm, k, out[f'{firm}|{k}'], flush=True)
    (H / 'STATS_25.json').write_text(json.dumps(out, indent=1))
