"""Per (profile, firm): one 3-year path per start (every 3rd day 2020-01-02 -> 2023-12-29) with the searched guard picks (challenge pick -> funded pick 3 days after the pass),
rebuy after a challenge loss or funded breach (fee each time), rewards every 30 days. -> FIRM_PATHS.json {prof|firm: {start: {...}}}"""
import json
from datetime import date, timedelta
import numpy as np
from common25 import FIRMS, PROFILES, H, stream
from firm_engine import load, run, MAXP
D0 = date(2020, 1, 1)
def starts(): a = date(2020, 1, 2); return [a + timedelta(days=i) for i in range(0, (date(2023, 12, 30) - a).days, 3)]
S = json.loads((H / 'SEARCH.json').read_text()); P = H / 'FIRM_PATHS_25.json'; out = json.loads(P.read_text()) if P.exists() else {}
for prof in PROFILES:
    for firm in FIRMS:
        key = f'{prof}|{firm}'
        if key in out or key not in S: continue
        E = load(stream(prof, firm)); first = np.searchsorted(E['day'], np.arange(E['nd'] + 1)); A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr'])
        pc = np.array(S[key]['challenge_pick']['p'], float); pf = np.array(S[key]['funded_pick']['p'], float); size = FIRMS[firm]['size']; fee = FIRMS[firm]['fee']; res = {}
        for st in starts():
            s = (st - D0).days; end = min(s + 1096, E['nd']); t = s; fees = 0.0; pays = []; firstf = None; lost = 0
            while t < end:
                fees += fee; op = np.zeros((MAXP, 2)); u, v = run(*A, first[t], t, end - t, 0, pc, op)
                if u != 1:
                    if u != 2: break
                    lost += 1; t = t + int(v); continue
                pd = t + int(v) - 1
                if firstf is None: firstf = pd - s
                tf = pd + 3
                if tf >= end: break
                op = np.zeros((MAXP, 2)); u, v = run(*A, first[tf], tf, end - tf, 1, pf, op)
                pays += [(int(tf + op[q, 0] - s), float(op[q, 1] * size)) for q in range(v)]
                if u >= -1: break
                lost += 1; t = tf + int(-u)
            res[str(st)] = dict(fees=round(fees), paid=round(sum(p for _, p in pays)), net=round(sum(p for _, p in pays) - fees), first_funded=firstf, lost=lost, pays=[(d, round(p)) for d, p in pays])
        out[key] = res; P.write_text(json.dumps(out)); v = list(res.values()); print(key, 'mean net', round(sum(x['net'] for x in v) / len(v)), 'median', sorted(x['net'] for x in v)[len(v) // 2], flush=True)
