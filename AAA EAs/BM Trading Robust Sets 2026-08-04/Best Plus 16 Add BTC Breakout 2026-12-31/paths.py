"""Owner 2026-12-31: "show me 2026 run and 2022-2026 runs on the profile as we have it ... on 25k and 100k". Profile = Best Plus 16 as built today (SWAP_LONG stream, FTMO prices).
One account path per start (2026-01-01 / 2022-01-03 -> 2026-12-15): challenge, then funded with payouts every 30 d, new challenge the day after any loss.
2-Step: firm engine (as best2s.path2026) 0.25% both phases, close at target, 80% split, fee refunded with the first payout; fee EUR 250 / 540 x 1.16 = $290 / $626.
1-Step: compare.py one-click P1 (installed guard, 0.25% challenge / 0.20% funded, trailing floor, real lot rounding per account size); fee $232 / $463. -> PATHS.json"""
import json, sys
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import addc as A
F2, CP = A.F2, A.CP; NAME = 'CMP_BP18_IN_SWAP_LONG'; SIZES = {25000: (290, 232), 100000: (626, 463)}; STARTS = (date(2026, 1, 1), date(2022, 1, 3))


def path2(start, r, size, fee):
    from firm_engine import run, MAXP
    E = F2.G['E']; D0 = F2.G['D0']; first = F2.G['first']; Ar = (E['day'], E['occ'], E['kind'], E['val'], E['ntr'])
    PC = F2.pch(r, 0, 0, 1); PF = F2.pfu(r, 0, 0, 0); PC[17] = PF[17] = fee / size; assert abs(F2.pch(r, 0, 0, 1)[17] - F2.FEE / F2.SIZE) < 1e-12
    dd = lambda i: (D0 + timedelta(days=int(i))).isoformat()  # noqa: E731
    t = (start - D0).days; ev = []; fees = 0.0; pays = []
    while t < E['nd'] - 5:
        fees += fee; op = np.zeros((MAXP, 2)); u, d = run(*Ar, first[t], t, E['nd'] - t, 0, PC, op)
        if u == 1:
            pd_ = t + int(d) - 1; ev.append(['challenge passed', dd(t), dd(pd_)]); tf = pd_ + 3; op = np.zeros((MAXP, 2)); uu, v = run(*Ar, first[tf], tf, E['nd'] - tf, 1, PF, op)
            p = [(dd(tf + int(op[q, 0])), round(float(op[q, 1] * size))) for q in range(v)]; pays += p
            if uu < -1: b = tf + int(-uu); ev.append(['FUNDED LOST', dd(tf), dd(b), len(p), sum(x[1] for x in p)]); t = b + 1; continue
            ev.append(['funded still running', dd(tf), None, len(p), sum(x[1] for x in p)]); break
        if u == 2: ev.append(['CHALLENGE LOST', dd(t), dd(t + int(d) - 1)]); t = t + int(d); continue
        ev.append(['challenge still running', dd(t), None]); break
    paid = sum(x[1] for x in pays)
    return dict(challenges=int(round(fees / fee)), fees=round(fees), payouts=len(pays), paid=paid, net=round(paid - fees), events=ev, pay_list=pays)


def path1(start, size, fee):
    FP = CP.F.FP; FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = CP.F.VARS['NEW_US2']
    for k, v in CP.P1.items(): setattr(FP, k, v)
    END = FP.pts(CP.WIN['IN'][2]); t = FP.pts(start); fees = paid = 0.0; ev = []; npay = 0; pl = []
    while t < END:
        fees += fee; ch = FP.phase(size, True, t, False, END)
        if ch['status'] != 'passed':
            ev.append(['CHALLENGE LOST' if ch['status'] == 'breach' else 'challenge still running', str(FP.pday(t)), str(FP.pday(ch['t'])) if ch['t'] else None])
            if ch['status'] != 'breach': break
            t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        ev.append(['challenge passed', str(FP.pday(t)), str(FP.pday(ch['t']))])
        tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(size, True, tf, True, END); p = sum(x for _, x in FP.PAYS); paid += p; npay += len(FP.PAYS); pl += [(str(FP.pday(x)), round(v)) for x, v in FP.PAYS]
        ev.append(['FUNDED LOST' if fu['status'] == 'breach' else 'funded still running', str(FP.pday(tf)), str(FP.pday(fu['t'])) if fu['status'] == 'breach' else None, len(FP.PAYS), round(p)])
        if fu['status'] != 'breach': break
        t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    return dict(challenges=int(round(fees / fee)), fees=round(fees), payouts=npay, paid=round(paid), net=round(paid - fees), events=ev, pay_list=pl)


if __name__ == '__main__':
    OUT = {}; A.init2(NAME)
    for st in STARTS:
        for size, (f2, f1) in SIZES.items(): OUT[f'2-Step 0.25% | ${size // 1000}k | from {st}'] = path2(st, .0025, size, f2)
    CP.init(NAME, 'IN')
    for st in STARTS:
        for size, (f2, f1) in SIZES.items(): OUT[f'1-Step one-click | ${size // 1000}k | from {st}'] = path1(st, size, f1); print(st, size, flush=True)
    (H / 'PATHS.json').write_text(json.dumps(OUT, indent=1, default=str))
    for k, v in OUT.items(): print(k, {x: v[x] for x in ('challenges', 'fees', 'payouts', 'paid', 'net')}); [print('   ', e) for e in v['events']]
