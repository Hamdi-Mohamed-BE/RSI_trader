"""Owner 2026-12-29 "add to it nasdaq 5m": Live profile 12 EAs + Nasdaq 5M (owner choice, outside the 2020-23 rule). Same engine / rules / MC seeds as study2.py
for FIX05 (pick), FIX1, DDL, FIX3; side by side with the 12-EA roster. -> RESULTS_NAS.json"""
import gzip, json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import study as S, study2 as S2, lanes  # noqa: E402
S2.VARIANTS = [('FIX05', 1.0), ('FIX1', 1.0), ('DDL', 1.0), ('FIX3', 1.0)]


def main():
    L = json.loads(gzip.open(H / 'lanes.json.gz', 'rt', encoding='utf-8').read()); SEL = json.loads((H / 'SELECTION.json').read_text()); out = {}
    for tag, roster in (('12', SEL['chosen']), ('13 +NAS5M', SEL['chosen'] + ['nasdaq-5m-candle-momentum'])):
        tier = dict(SEL['tier'], **{'nasdaq-5m-candle-momentum': 0.01}); cands = sorted([c for k in roster for c in L[k] if S.T0 <= c['op'] < S.T1], key=lambda c: c['op'])
        cl = sorted(cands, key=lambda c: c['cl'] or c['op']); o = out[tag] = dict(R_2020=lanes.stats(cl, S.T0, S.T1), R_2024=lanes.stats(cl, S.T24, S.T1), history={}, mc={})
        for t0, ht in ((S.T0, 'from_2020'), (S.T24, 'from_2024')):
            for s, sc in S2.VARIANTS:
                _, r = S2.hist(cands, tier, t0, s, sc); o['history'][f'{ht} {s}'] = dict(final=round(r[0]), max_eq_dd=round(r[1], 4), low_equity=round(r[2]), max_bal_dd=round(r[3], 4), trades=r[4])
        for weeks, stress, key in ((156, False, 'w156 BASE'), (156, True, 'w156 STRESS')):
            o['mc'][key] = S2.mc(cands, tier, weeks, stress, S.SEED + weeks + stress)
        print(tag, json.dumps(o)[:3000], flush=True); (H / 'RESULTS_NAS.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__': main()
