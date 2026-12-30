"""Opposite same-symbol positions open at the same time: inside each profile (FundingPips forbids hedging in one account) and between profiles
(FTMO / FundingPips / FundedNext forbid opposite positions across accounts, any firm). Window 2022-01-03 -> 2026-12-15. -> OVERLAP.json"""
import json, itertools
from pathlib import Path
B = Path(__file__).resolve().parent.parent
S = {'STD': 'Current vs Steady 2026-12-30/INPUTS-S20_STDNAS.json', 'CUR': 'Best 1-Step Nasdaq Skip 2026-12-26/INPUTS-SK_CUR.json', 'PLUS16': 'Best 1-Step Nasdaq Skip 2026-12-26/INPUTS-SK_ADD16.json',
     'PA': 'Three Profiles 2026-12-24/INPUTS-PANG.json', 'PB': 'Three Profiles 2026-12-24/INPUTS-PBNG.json', 'AGG': 'Aggressive Top EAs 2026-12-24/INPUTS-AGGNG.json'}
T0 = 1641164400
def pos(k):
    t1 = json.loads((B / S[k]).read_text())['year_end_exclusive_epoch']
    return [(c['symbol'], c['op'], c['cl'] if c['cl'] else t1, 1 if c['side'] == 'Long' else -1, c['ea']) for c in json.loads((B / S[k]).read_text())['candidates'] if c['op'] >= T0 and (c['cl'] or t1) > c['op']]
P = {k: pos(k) for k in S}
def opp(a, b, same):
    n = 0; days = set(); ex = {}
    bs = {}
    for x in b: bs.setdefault(x[0], []).append(x)
    for x in a:
        for y in bs.get(x[0], []):
            if same and y is x: continue
            if x[3] != y[3] and x[1] < y[2] and y[1] < x[2] and (not same or x[1] <= y[1]):
                n += 1; days.add(max(x[1], y[1]) // 86400); key = ' vs '.join(sorted((x[4], y[4]))); ex[key] = ex.get(key, 0) + 1
    return dict(pairs=n, days=len(days), top=dict(sorted(ex.items(), key=lambda kv: -kv[1])[:6]))
out = {'inside': {k: opp(P[k], P[k], True) for k in S}, 'between': {f'{a}|{b}': opp(P[a], P[b], False) for a, b in itertools.combinations(S, 2)}}
json.dump(out, open(Path(__file__).parent / 'OVERLAP.json', 'w'), indent=1)
for k, v in out['inside'].items(): print('inside', k, v)
for k, v in out['between'].items(): print('between', k, v['pairs'], v['days'])
