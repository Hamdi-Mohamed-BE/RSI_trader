"""Firm per profile (owner: each profile on a different firm). Uses the saved MC paths of sim30.py (same seed -> same 28-day block draws for every profile, so path-wise sums keep
the profiles' correlation). One account per profile; FN_2S25 is a $25k account (FundedNext bans EAs from $50k). -> COMBOS.json"""
import itertools, json
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; FIRM = dict(FTMO_1S='FTMO', FTMO_2S='FTMO', FP_STD='FP', FP_PRO='FP', T5_HS='T5', FN_2S25='FN'); TYPES = list(FIRM)
def M(t, p, tag=''): return np.load(H / f'mc_{t}@0.5_{p}{tag}.npy')
def FF(t, p): return np.load(H / f'mcff_{t}@0.5_{p}.npy')
def summ(Ms, FFs):
    tot = sum(m.sum(1) for m in Ms); first = np.min([f[:, 0] for f in FFs], 0); funded = np.sum([f[:, 0] <= 90 for f in FFs], 0)
    return dict(month_median=round(float(np.median(tot) / 36)), month_mean=round(float(tot.mean() / 36)), total_3y_median=round(float(np.median(tot))), total_3y_p10=round(float(np.percentile(tot, 10))),
                total_3y_p90=round(float(np.percentile(tot, 90))), loss_3y_pct=round(100 * float((tot < 0).mean()), 1), first_year_mean=round(float(sum(m[:, :12].sum(1) for m in Ms).mean())),
                months_zero_or_less_pct=round(100 * float((sum(Ms) <= 0).mean()), 1), any_funded_90d=round(100 * float((first <= 90).mean()), 1), expected_funded_90d=round(float(funded.mean()), 2))
out = dict(single={}, combos=[])
for p in ('PA', 'PB', 'PC', 'CUR'):
    for t in TYPES: out['single'][f'{p}|{t}'] = summ([M(t, p)], [FF(t, p)]) | dict(cost005_month_median=round(float(np.median(M(t, p, '_cost0.05').sum(1)) / 36)))
for a, b, c in itertools.product(TYPES, repeat=3):
    if len({FIRM[a], FIRM[b], FIRM[c]}) < 3: continue
    s = summ([M(a, 'PA'), M(b, 'PB'), M(c, 'PC')], [FF(a, 'PA'), FF(b, 'PB'), FF(c, 'PC')])
    s['cost005_month_median'] = round(float(np.median(sum(M(x, y, '_cost0.05').sum(1) for x, y in ((a, 'PA'), (b, 'PB'), (c, 'PC')))) / 36))
    out['combos'].append(dict(A=a, B=b, C=c) | s)
out['combos'].sort(key=lambda x: -x['month_median'])
(H / 'COMBOS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
for k, v in out['single'].items(): print(k, v)
for x in out['combos'][:12]: print(x)
