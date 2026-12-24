"""Comparison combos added after seeing that the installed profile alone out-earns each of A/B/C: same firms (FTMO 1-Step, The5ers HS, FundingPips Standard). -> EXTRA.json"""
import json
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; exec((H / 'combos.py').read_text(encoding='utf-8').split('out = dict(')[0])
F = ('FTMO_1S', 'T5_HS', 'FP_STD'); res = {}
for name, profs in {'A/B/C': ('PA', 'PB', 'PC'), 'CUR x3 (same trades on 3 firms)': ('CUR', 'CUR', 'CUR'), 'CUR + A + B': ('CUR', 'PA', 'PB'), 'CUR + A + C': ('CUR', 'PA', 'PC'), 'CUR + B + A': ('CUR', 'PB', 'PA')}.items():
    s = summ([M(t, p) for t, p in zip(F, profs)], [FF(t, p) for t, p in zip(F, profs)])
    s['cost005_month_median'] = round(float(np.median(sum(M(t, p, '_cost0.05').sum(1) for t, p in zip(F, profs))) / 36))
    # all accounts lose money in the same month
    Ms = [M(t, p) for t, p in zip(F, profs)]; s['corr_monthly'] = [round(float(np.corrcoef(Ms[i].ravel(), Ms[j].ravel())[0, 1]), 2) for i, j in ((0, 1), (0, 2), (1, 2))]
    res[name] = dict(firms=dict(zip(profs, F)) if len(set(profs)) == 3 else list(zip(profs, F))) | s; print(name, res[name])
(H / 'EXTRA.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
