"""Addendum 1 screen: trailing stop + re-entry (RULES.md). uv run --with numba python trail.py"""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np
import engine as E
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / 'Calyx Research Pipeline'))
import data_split, robustness  # noqa: E402
H = Path(__file__).resolve().parent; SY = ['USTEC', 'US500', 'US30']; START, END = '2019-07-16', '2026-11-28'; SPL = data_split.research_split(START, END)
W = {k: (SPL[n]['start'], SPL[n]['end_exclusive']) for k, n in (('dev', 'development'), ('val', 'validation'), ('oos', 'oos'))}; W['all'] = (START, END)
YEARS = {str(y): (f'{y}-01-01' if y > 2019 else START, f'{y + 1}-01-01' if y < 2026 else END) for y in range(2019, 2027)}
Dd = {s: E.Data(s) for s in SY}; res = {}
for anyc in (False, True):
    for k in (0.5, 1.0, 1.5):
        name = f"T{k}_{'EA' if anyc else 'E1'}"; legs = {s: E.run_trail(Dd[s], k, anyc) for s in SY}
        op = np.concatenate([legs[s]['op'] for s in SY]); cl = np.concatenate([legs[s]['cl'] for s in SY]); r = np.concatenate([legs[s]['r'] for s in SY]) / 3; o = np.argsort(cl)
        sets = {**{s: (legs[s]['op'], legs[s]['cl'], legs[s]['r'], legs[s]['why']) for s in SY}, 'BASKET': (op[o], cl[o], r[o], np.concatenate([legs[s]['why'] for s in SY])[o])}
        for s, (a_op, a_cl, a_r, a_w) in sets.items():
            key = f'{name}:{s}'; oo = np.argsort(a_cl); tm = robustness.three_monte_carlo(list(a_r[oo]), runs=1000, seed=20261104)
            ws = {w: E.stats(a_op, a_r, *v, cl=a_cl) for w, v in W.items()}
            res[key] = dict(windows=ws, years={y: E.stats(a_op, a_r, *v)['total_r'] for y, v in YEARS.items()}, mc=dict(resample=tm['resample']['red_pct'], randomize=tm['randomize']['both']['red_pct']),
                            exits=dict(Counter({1: 'ibs', 2: 'trail', 3: 'end'}[int(x)] for x in a_w)), distinct_days_per_month=round(len({int(x) // 86400 for x in a_op}) / 88.4, 2))
            a = ws['all']; res[key]['freq_target'] = 8.7 <= a['per_month'] <= 17.4
            res[key]['gate_partial'] = dict(pf=(a['pf'] or 0) >= 1.15, dev_val=ws['dev']['total_r'] > 0 and ws['val']['total_r'] > 0, best5=(a.get('without_best5') or -1) > 0,
                                            mc=tm['resample']['red_pct'] <= 5 and tm['randomize']['both']['red_pct'] <= 10)
            print(key, {x: a.get(x) for x in ('trades', 'per_month', 'per_week', 'total_r', 'pf', 'win', 'closed_dd_r', 'without_best5')}, 'days/m', res[key]['distinct_days_per_month'],
                  'dev/val/oos', [(ws[w]['total_r'], ws[w]['pf']) for w in ('dev', 'val', 'oos')], res[key]['mc'], res[key]['exits'], 'FREQ' if res[key]['freq_target'] else '',
                  'PASS' if all(res[key]['gate_partial'].values()) else '', flush=True)
(H / 'TRAIL.json').write_text(json.dumps(res, indent=1, default=str), encoding='utf-8')
