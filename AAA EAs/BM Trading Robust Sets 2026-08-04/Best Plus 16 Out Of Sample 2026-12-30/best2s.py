"""Owner 2026-12-31 "be honest which is the best profile overall? show 2026 run on 25k for each" (has an FTMO 2-Step). Same firm engine + rules as ftmo2step.py
(2-Step $25k, close all at target in the challenge, funded firm limits only, payout every 30 d at 80%, fee $290 refunded with the 1st reward).
Profiles on FTMO-price streams 2022-26: STD = Steady 12 (14 charts), CUR = Current 12 (11 EAs), BP18 = Best Plus 16 (18 charts). Risk 0.25 / 0.4 / 0.5 % (same each phase).
(a) every weekday start 2022-01-03 -> 2025-12-15 (in-sample), (b) the single 2026 path (bought 2026-01-01, rebuy after a loss). -> BEST2S.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'Three Profiles 2026-12-24/firm_guards'))
import ftmo2step as F2
PROF = {'STD': 'Steady 12', 'CUR': 'Current 12', 'BP18': 'Best Plus 16'}; RISKS = (.0025, .004, .005)


def init(nm):
    from firm_engine import load
    f = H / f'INPUTS-CMP_{nm}_IN.json'; E = load(f); F2.G.update(E=E, D0=date.fromisoformat(json.loads(f.read_text())['window'][0]), first=np.searchsorted(E['day'], np.arange(E['nd'] + 1)))


def path2026(r):
    from firm_engine import run, MAXP
    E = F2.G['E']; D0 = F2.G['D0']; first = F2.G['first']; A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr']); PC = F2.pch(r, 0, 0, 1); PF = F2.pfu(r, 0, 0, 0)
    dd = lambda i: (D0 + timedelta(days=int(i))).isoformat()  # noqa: E731
    t = (date(2026, 1, 1) - D0).days; ev = []; fees = 0.0; pays = []
    while t < E['nd'] - 5:
        fees += F2.FEE; op = np.zeros((MAXP, 2)); u, d = run(*A, first[t], t, E['nd'] - t, 0, PC, op)
        if u == 1:
            pd_ = t + int(d) - 1; ev.append(['passed', dd(pd_)]); tf = pd_ + 3; op = np.zeros((MAXP, 2)); uu, v = run(*A, first[tf], tf, E['nd'] - tf, 1, PF, op)
            p = [(dd(tf + int(op[q, 0])), round(float(op[q, 1] * F2.SIZE))) for q in range(v)]; pays += p
            if uu < -1: b = tf + int(-uu); ev.append(['FUNDED LOST', dd(b)]); t = b + 1; continue
            break
        if u == 2: ev.append(['CHALLENGE LOST', dd(t + int(d) - 1)]); t = t + int(d); continue
        ev.append(['still running', dd(t)]); break
    paid = sum(x[1] for x in pays)
    return dict(events=ev, challenges=int(round(fees / F2.FEE)), payouts=pays, paid=paid, net=round(paid - fees))


def main():
    out = {}; ss = F2.starts(date(2022, 1, 3), date(2025, 12, 15))
    for nm in PROF:
        with ProcessPoolExecutor(11, initializer=init, initargs=(nm,)) as ex:
            for r in RISKS:
                c = (r, 0, 0, 1); f = (r, 0, 0, 0); sm = F2.summ(list(ex.map(F2.one, [(s, c, f) for s in ss], chunksize=24)))
                p = ex.submit(path2026, r).result(); k = f'{PROF[nm]} {r*100:.2f}%'; out[k] = dict(all_starts=sm, path2026=p); print(k, json.dumps(sm), '\n  2026', json.dumps({x: p[x] for x in ('events', 'challenges', 'paid', 'net')}), flush=True)
    (H / 'BEST2S.json').write_text(json.dumps(out, indent=1, default=str))


if __name__ == '__main__': main()
