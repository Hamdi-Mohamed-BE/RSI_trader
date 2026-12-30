"""Guard picks were searched on 2020-23 starts, and the combos use 2020-23 starts (in-sample). Check on starts the search never saw: every 3rd day 2024-01-01 -> 2025-12-14,
12-month horizon, same path rules (rebuy after a loss, rewards every 30 days). -> RECENT.json {account: {...}}"""
import json, sys
from datetime import date, timedelta
import importlib.util
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import ftmo1_25 as ftmo1
from concurrent.futures import ProcessPoolExecutor
D0 = date(2020, 1, 1); HZ = 365
def starts(): a = date(2024, 1, 1); return [a + timedelta(days=i) for i in range(0, (date(2025, 12, 14) - a).days, 3)]
def summ(v):
    net = np.array([x['net'] for x in v]); ff = [x['first_funded'] for x in v]
    return dict(n=len(v), net12_mean=round(float(net.mean())), net12_median=round(float(np.median(net))), net12_p10=round(float(np.percentile(net, 10))), neg=round(100 * float((net < 0).mean()), 1),
                funded_90=round(100 * sum(1 for x in ff if x is not None and x <= 90) / len(v), 1), funded_365=round(100 * sum(1 for x in ff if x is not None) / len(v), 1),
                losses_mean=round(float(np.mean([x['lost'] for x in v])), 2))
def f1path(start):
    FP = ftmo1.F.FP; t = FP.pts(start); END = min(FP.pts(start + timedelta(days=HZ)), FP.pts(FP.END)); pays = []; fees = 0; first = None; lost = 0
    while t < END:
        fees += ftmo1.FEE; ch = FP.phase(ftmo1.SIZE, True, t, False, END)
        if ch['status'] != 'passed':
            if ch['status'] != 'breach': break
            lost += 1; t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        if first is None: first = (FP.pday(ch['t']) - start).days
        tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(ftmo1.SIZE, True, tf, True, END); pays += [p for x, p in FP.PAYS]
        if fu['status'] != 'breach': break
        lost += 1; t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    return dict(net=round(sum(pays) - fees), first_funded=first, lost=lost)
if __name__ == '__main__':
    _s = importlib.util.spec_from_file_location('pfc_common', H / 'common25.py'); CM = importlib.util.module_from_spec(_s); _s.loader.exec_module(CM)
    FIRMS, PROFILES, stream = CM.FIRMS, CM.PROFILES, CM.stream
    from firm_engine import load, run, MAXP
    out = {}; S = json.loads((H / 'SEARCH.json').read_text())
    for st in ('STD', 'STD_NO', 'NDX_NO', 'GJB_NO'):
        with ProcessPoolExecutor(8, initializer=ftmo1.init, initargs=(st,)) as ex: out[f'F1S|{st}'] = summ(list(ex.map(f1path, starts(), chunksize=8)))
        print(f'F1S|{st}', out[f'F1S|{st}'], flush=True)
    for prof in PROFILES:
        for firm in FIRMS:
            key = f'{prof}|{firm}'; E = load(stream(prof, firm)); first = np.searchsorted(E['day'], np.arange(E['nd'] + 1)); A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr'])
            pc = np.array(S[key]['challenge_pick']['p'], float); pf = np.array(S[key]['funded_pick']['p'], float); size = FIRMS[firm]['size']; fee = FIRMS[firm]['fee']; v = []
            for stt in starts():
                s = (stt - D0).days; end = min(s + HZ, E['nd']); t = s; fees = 0.0; paid = 0.0; firstf = None; lost = 0
                while t < end:
                    fees += fee; op = np.zeros((MAXP, 2)); u, d = run(*A, first[t], t, end - t, 0, pc, op)
                    if u != 1:
                        if u != 2: break
                        lost += 1; t = t + int(d); continue
                    pd = t + int(d) - 1; firstf = pd - s if firstf is None else firstf; tf = pd + 3
                    if tf >= end: break
                    op = np.zeros((MAXP, 2)); u, d = run(*A, first[tf], tf, end - tf, 1, pf, op); paid += float(op[:d, 1].sum()) * size
                    if u >= -1: break
                    lost += 1; t = tf + int(-u)
                v.append(dict(net=round(paid - fees), first_funded=firstf, lost=lost))
            k = f"{firm}|{prof}_{'FP' if firm.startswith('FP') else 'NO'}"; out[k] = summ(v); print(k, out[k], flush=True)
    (H / 'RECENT_25.json').write_text(json.dumps(out, indent=1))
