"""Firms / profiles / grids (PLAN.md). Firm engine + grid = Three Profiles 2026-12-24/firm_guards (rules checked 2026-12-24); FundingPips fees x 1.1 (Swing add-on)."""
import itertools, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; FG = H.parent / 'Three Profiles 2026-12-24/firm_guards'; sys.path.insert(0, str(FG))
EUR = 1.16
FIRMS = {'FTMO_2S': dict(name='FTMO 2-Step $100k', size=1e5, fee=540 * EUR, v=(.10, .05, 4, 0, .10, .05, 0, .80, 540 * EUR / 1e5, 0.0)),
         'FP_STD': dict(name='FundingPips Standard $100k + Swing', size=1e5, fee=652 * 1.1, v=(.08, .05, 3, 0, .10, .05, 1, .80, 0.0, .01)),
         'FP_PRO': dict(name='FundingPips Pro $100k + Swing', size=1e5, fee=466 * 1.1, v=(.06, .06, 0, 0, .06, .03, 1, .80, 0.0, .01)),
         'T5_HS': dict(name='The5ers High Stakes $100k', size=1e5, fee=405, v=(.10, .05, 0, 3, .08, .04, 1, .80, 405 / 1e5, 0.0)),
         'FN_2S25': dict(name='FundedNext 2-Step $25k', size=2.5e4, fee=200, v=(.08, .05, 5, 0, .10, .05, 1, .80, 0.0, 0.0))}
PROFILES = ('STD', 'NDX', 'GJB', 'PA', 'PB')
def stream(prof, firm): return H / f"INPUTS-{prof}_{'FP' if firm.startswith('FP') else 'NO'}.json"
R = 0.005
def grids(firm):
    s = 0.6 if firm == 'FP_PRO' else (0.8 if firm == 'T5_HS' else 1.0)
    ch = [(R, Ld * s, Dr * s, Oc, Bf * s, Hc * s, 0.0, Tg) for Ld, Dr, Oc, Bf, Hc, Tg in itertools.product((0, .02, .03, .04), (0, .03, .04), (0, .025, .04), (0, .02), (0, .035, .045), (0, 1))]
    fu = [(R, Ld * s, Dr * s, Oc, Bf * s, Hc * s, Hf * s, 0.0) for Ld, Dr, Oc, Bf, Hc, Hf in itertools.product((0, .02, .03, .04), (0, .03, .04), (0, .025, .04), (0, .02), (0, .035, .045), (0, .01))]
    full = lambda g: np.array([list(x) + [0.0] + list(FIRMS[firm]['v']) for x in g], float)   # noqa: E731
    return full(ch), full(fu)
def nrules(p): return sum(1 for x in p[1:8] if x > 0)

# $25k accounts (prices from third-party listings checked 2026-12-29; confirm at checkout)
F25 = {'FTMO_2S': 250 * EUR, 'FP_STD': 156 * 1.1, 'FP_PRO': 109 * 1.1, 'T5_HS': 195.0, 'FN_2S25': 200.0}
for _k, _f in F25.items():
    _v = list(FIRMS[_k]['v'])
    if _k in ('FTMO_2S', 'T5_HS'): _v[8] = _f / 2.5e4
    FIRMS[_k] = dict(FIRMS[_k], size=2.5e4, fee=_f, v=tuple(_v), name=FIRMS[_k]['name'].replace('$100k', '$25k'))
