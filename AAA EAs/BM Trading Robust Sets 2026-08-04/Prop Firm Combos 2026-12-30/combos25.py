"""Combos (PLAN.md): COPY = one profile (no-opposite version) on several accounts; SPLIT = Steady US100 lanes on some accounts + gold / USDJPY / BTC lanes on others.
Non-FTMO firms at most one account per combo; FTMO several (<= $400k total). Same start date for every account. -> COMBOS.json"""
import itertools, json, statistics as st
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
A = {}
for prof, v in json.loads((H / 'F1S_PATHS_25.json').read_text()).items(): A[f'F1S|{prof}'] = v
for k, v in json.loads((H / 'FIRM_PATHS_25.json').read_text()).items(): p, f = k.split('|'); A[f"{f}|{p}_{'FP' if f.startswith('FP') else 'NO'}"] = v
FIRM = lambda k: k.split('|')[0]; PROF = lambda k: k.split('|')[1].replace('_NO', '').replace('_FP', '')   # noqa: E731
STARTS = sorted(set.intersection(*[set(v) for v in A.values()]))
def summ(keys):
    net = np.array([sum(A[k][s]['net'] for k in keys) for s in STARTS]); fees = np.array([sum(A[k][s]['fees'] for k in keys) for s in STARTS])
    ff = [min([A[k][s]['first_funded'] for k in keys if A[k][s]['first_funded'] is not None] or [9999]) for s in STARTS]
    lost = np.array([sum(A[k][s]['lost'] for k in keys) for s in STARTS])
    mo = np.zeros((len(STARTS), 36))
    for i, s in enumerate(STARTS):
        for k in keys:
            for d, p in A[k][s]['pays']:
                if d < 1096: mo[i, min(35, d // 30)] += p
    return dict(accounts=list(keys), n=len(STARTS), net_mean=round(float(net.mean())), net_median=round(float(np.median(net))), net_p10=round(float(np.percentile(net, 10))),
                net_p90=round(float(np.percentile(net, 90))), neg=round(100 * float((net < 0).mean()), 1), fees_mean=round(float(fees.mean())), losses_mean=round(float(lost.mean()), 2),
                any_funded_60=round(100 * sum(x <= 60 for x in ff) / len(ff), 1), any_funded_90=round(100 * sum(x <= 90 for x in ff) / len(ff), 1),
                months_paid=round(float((mo > 0).mean() * 100), 1), net_mean_2022_23=round(float(net[[i for i, s in enumerate(STARTS) if s >= '2022']].mean())),
                net_mean_2020_21=round(float(net[[i for i, s in enumerate(STARTS) if s < '2022']].mean())))
fams = {f'COPY {P}': [k for k in A if PROF(k) == P and k != 'F1S|STD'] for P in ('STD', 'PA', 'PB')}
fams['SPLIT'] = [k for k in A if PROF(k) in ('NDX', 'GJB')]
out = {'singles': sorted([summ([k]) for k in A], key=lambda x: -x['net_median'])}
for fam, keys in fams.items():
    res = []
    for n in (2, 3, 4):
        for c in itertools.combinations(keys, n):
            fs = [FIRM(k) for k in c]
            if any(fs.count(f) > 1 for f in set(fs) if f not in ('F1S', 'FTMO_2S')): continue   # FTMO allows several accounts (<= $400k); others one per combo
            if fam == 'SPLIT' and not ({PROF(k) for k in c} == {'NDX', 'GJB'}): continue
            res.append(summ(c))
    out[fam] = sorted(res, key=lambda x: (-x['net_median'], -x['net_p10']))
(H / 'COMBOS_25.json').write_text(json.dumps(out, indent=1))
for x in out['singles']: print('single', x['accounts'], x['net_median'], x['net_p10'], x['neg'], x['any_funded_90'])
for fam in out:
    if fam == 'singles': continue
    for n in (2, 3, 4):
        r = [x for x in out[fam] if len(x['accounts']) == n][:3]
        for x in r: print(fam, n, x['accounts'], 'median', x['net_median'], 'p10', x['net_p10'], 'neg', x['neg'], 'fees', x['fees_mean'], 'funded90', x['any_funded_90'], '20-21', x['net_mean_2020_21'], '22-23', x['net_mean_2022_23'])
