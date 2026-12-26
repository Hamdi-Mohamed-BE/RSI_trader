"""Owner 2026-12-26 "can you find it": what reproduces QuantLab's numbers (trail: $10k -> $65k, 56% win, PF 1.25, DD 27%; close: $84k, DD 19%; exit test: 1,260 trades,
close = +285R, 3R target +130R). Native runs QL_TRAIL_SKIP / QL_CLOSE / QL_TRAIL_REPLACE (video rules, carry skip = their Mar-7-2025 example) + replays on those ledgers:
fixed 1% vs their adaptive risk (0.5-2x ATR now vs normal), and a LOOK-AHEAD test (entry at the 09:30 open instead of after the 09:35 close). -> FIND_QL.json"""
import importlib.util, json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD); BD.H = H
A = np.load(B / 'Best 1-Step Since 2019 2026-12-15/bars/USTEC_m1.npy')


def led(k):
    P = sorted(BD.positions(k), key=lambda p: p['op']); L = []
    for p in P:
        if p['sl'] <= 0: continue
        d = abs(p['fill'] - p['sl']); R = (p['gross'] + p['com'] + p['swap']) / (d * p['vol'])
        i = np.searchsorted(A[:, 0], p['op'] - 300); o930 = A[i, 1] if i < len(A) and abs(A[i, 0] - (p['op'] - 300)) < 61 else p['fill']
        L.append(dict(t=p['op'], R=R, d=d, Rla=R + (p['fill'] - o930) * p['side'] / d))
    return L


def comp(R, f, r, start=10000):
    b = start; pk = b; dd = 0
    for x, ff in zip(R, f): b *= 1 + r * ff * x; pk = max(pk, b); dd = max(dd, 1 - b / pk)
    return round(b), round(dd * 100, 1)


out = {}
for k in ('QL_TRAIL_SKIP', 'QL_CLOSE', 'QL_TRAIL_REPLACE', 'DIOFF_1PCT', 'DION_1PCT'):
    L = led(k); R = np.array([x['R'] for x in L]); RL = np.array([x['Rla'] for x in L]); D = np.array([x['d'] for x in L])
    f = np.ones(len(L)); f[60:] = [min(2, max(0.5, D[i] / np.median(D[i - 60:i]))) for i in range(60, len(L))]
    st = lambda v: dict(R=round(float(v.sum()), 1), R_per_trade=round(float(v.mean()), 3), win=round(float((v > 0).mean() * 100), 1), PF=round(float(v[v > 0].sum() / -v[v < 0].sum()), 2))  # noqa: E731
    o = dict(trades=len(L), first=datetime.fromtimestamp(L[0]['t'], timezone.utc).date().isoformat(), **st(R))
    for r in (0.01, 0.015): o[f'$10k fixed {r*100:g}%'] = comp(R, np.ones(len(R)), r); o[f'$10k adaptive base {r*100:g}%'] = comp(R, f, r)
    o['LOOKAHEAD entry at 09:30 open'] = dict(**st(RL), fixed_1pct=comp(RL, np.ones(len(RL)), 0.01), adaptive_1pct=comp(RL, f, 0.01))
    out[k] = o; print(k, json.dumps(o))
(H / 'FIND_QL.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


# ---- part 2: yearly, the 2025-03-07 example, no-spread, risk needed for $65k / $84k
def yearly(L):
    y = {}
    for x in L: y.setdefault(datetime.fromtimestamp(x['t'], timezone.utc).year, []).append(x['R'])
    return {k: dict(trades=len(v), R=round(sum(v), 1)) for k, v in sorted(y.items())}


P2 = {}
for k, target in (('QL_TRAIL_SKIP', 65000), ('QL_CLOSE', 84000)):
    L = led(k); R = np.array([x['R'] for x in L]); D = np.array([x['d'] for x in L])
    f = np.ones(len(L)); f[60:] = [min(2, max(0.5, D[i] / np.median(D[i - 60:i]))) for i in range(60, len(L))]
    sp = []
    for x in L:
        i = np.searchsorted(A[:, 0], x['t'], 'right') - 1; sp.append(A[i, 6] * 0.01 / x['d'] if i >= 0 else 0.0)   # USTEC point = 0.01
    RN = R + np.array(sp)
    lo, hi = 0.002, 0.08
    for _ in range(40):
        m = (lo + hi) / 2; lo, hi = (m, hi) if comp(R, f, m)[0] < target else (lo, m)
    P2[k] = dict(yearly=yearly(L), adaptive_base_for_target=dict(target=target, base_pct=round(hi * 100, 2), end_dd=comp(R, f, hi)),
                 no_spread=dict(R=round(float(RN.sum()), 1), R_per_trade=round(float(RN.mean()), 3), win=round(float((RN > 0).mean() * 100), 1), adaptive_1pct=comp(RN, f, 0.01)),
                 mean_spread_R=round(float(np.mean(sp)), 4))
    print(k, json.dumps(P2[k]))
BD.H = H
for p in BD.positions('QL_TRAIL_SKIP'):
    t = datetime.fromtimestamp(p['op'], timezone.utc)
    if t.date().isoformat() in ('2025-01-24', '2025-03-07'): print('example', t, p['side'], p['fill'], [(datetime.fromtimestamp(e[0], timezone.utc).isoformat(), e[1], round((e[1] - p['fill']) * p['side'], 1), e[4]) for e in p['exits']])
out['part2'] = P2; (H / 'FIND_QL.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


# ---- part 3: no spread (futures-like fills) + adaptive: base risk that gives $65k / $84k, and its drawdown; their fixed-risk claim (same money, DD 39%)
P3 = {}
for k, target in (('QL_TRAIL_SKIP', 65000), ('QL_CLOSE', 84000)):
    L = led(k); R = np.array([x['R'] for x in L]); D = np.array([x['d'] for x in L])
    f = np.ones(len(L)); f[60:] = [min(2, max(0.5, D[i] / np.median(D[i - 60:i]))) for i in range(60, len(L))]
    RN = R + np.array([A[np.searchsorted(A[:, 0], x['t'], 'right') - 1, 6] * 0.01 / x['d'] for x in L]); ones = np.ones(len(L))
    def solve(ff):
        lo, hi = 0.002, 0.08
        for _ in range(40):
            m = (lo + hi) / 2; lo, hi = (m, hi) if comp(RN, ff, m)[0] < target else (lo, m)
        return round(hi * 100, 2), comp(RN, ff, hi)
    P3[k] = dict(target=target, adaptive=solve(f), fixed=solve(ones), win=round(float((RN > 0).mean() * 100), 1), PF=round(float(RN[RN > 0].sum() / -RN[RN < 0].sum()), 2),
                 R=round(float(RN.sum()), 1), trades=len(L))
    print(k, json.dumps(P3[k]))
out['part3'] = P3; (H / 'FIND_QL.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
