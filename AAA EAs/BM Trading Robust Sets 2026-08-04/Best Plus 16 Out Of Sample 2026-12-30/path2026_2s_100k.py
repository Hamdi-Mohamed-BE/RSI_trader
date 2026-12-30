"""Owner 2026-12-30 "show 2026 run on 2 step": one FTMO 2-Step $25k path from 2026-01-01 with the installed 2-Step pick (challenge 0.25% + close at target, funded 0.25%
firm limits only), firm engine as ftmo2step.py; payout every 30 days (80%, fee $290 refunded with the 1st reward); a lost challenge / funded account -> buy a new
challenge the next day (fee again). Data to 2026-12-15. 1-Step comparison = RUN2026_25K.json (compare.py engine). -> PATH2026_2S_100K.json"""
import json, sys
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'Three Profiles 2026-12-24/firm_guards'))
import ftmo2step as F2
F2.SIZE = 1e5; F2.FEE = 509.0   # 2026-12-30 $100k copy: FTMO 2-Step EUR 439
F2.V = (.10, .05, 4, 0, .10, .05, 0, .80, F2.FEE / F2.SIZE, 0.0)
from firm_engine import load, run, MAXP
f = H / 'INPUTS-CMP_BP18_IN.json'; E = load(f); D0 = date.fromisoformat(json.loads(f.read_text())['window'][0]); first = np.searchsorted(E['day'], np.arange(E['nd'] + 1))
A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr']); PC = F2.pch(.0025, 0, 0, 1); PF = F2.pfu(.0025, 0, 0, 0); dd = lambda i: (D0 + timedelta(days=int(i))).isoformat()  # noqa: E731
t = (date(2026, 1, 1) - D0).days; ev = []; fees = 0.0; pays = []
while t < E['nd'] - 5:
    fees += F2.FEE; op = np.zeros((MAXP, 2)); u, d = run(*A, first[t], t, E['nd'] - t, 0, PC, op)
    if u == 1:
        pd_ = t + int(d) - 1; ev.append(dict(event='challenge passed (both phases)', bought=dd(t), date=dd(pd_), days=int(d)))
        tf = pd_ + 3; op = np.zeros((MAXP, 2)); uu, v = run(*A, first[tf], tf, E['nd'] - tf, 1, PF, op)
        p = [dict(date=dd(tf + int(op[q, 0])), usd=round(float(op[q, 1] * F2.SIZE))) for q in range(v)]; pays += p
        ev.append(dict(event='funded from', date=dd(tf), payouts=p))
        if uu < -1: b = tf + int(-uu); ev.append(dict(event='FUNDED ACCOUNT LOST', date=dd(b))); t = b + 1; continue
        break
    if u == 2: ev.append(dict(event='CHALLENGE LOST', bought=dd(t), date=dd(t + int(d) - 1))); t = t + int(d); continue
    ev.append(dict(event='challenge still running at data end', bought=dd(t))); break
paid = sum(x['usd'] for x in pays); out = dict(events=ev, challenges=int(round(fees / F2.FEE)), fees=round(fees), payouts=len(pays), paid=paid, net=round(paid - fees))
(H / 'PATH2026_2S_100K.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
r1 = H.parent / 'Best Plus 16 18 FTMO Sim 2026-12-30/RUN2026_25K.json'
if r1.exists(): print('1-STEP', json.dumps({k: v for k, v in json.loads(r1.read_text()).items() if not isinstance(v, (list, dict))})[:800])
