"""Firm parameters, profiles and grids (PLAN.md)."""
import itertools
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; P = H.parent; B = P.parent
EUR = 1.16
# p[9..18]: target1, target2, min trading days, min profitable days, max loss, daily, daily basis, split, refund (fraction of size), min payout
FIRMS = {'FTMO_2S': dict(name='FTMO 2-Step', size=1e5, fee=540 * EUR, v=(.10, .05, 4, 0, .10, .05, 0, .80, 540 * EUR / 1e5, 0.0)),
         'FP_STD': dict(name='FundingPips Standard', size=1e5, fee=652, v=(.08, .05, 3, 0, .10, .05, 1, .80, 0.0, .01)),
         'FP_PRO': dict(name='FundingPips Pro', size=1e5, fee=466, v=(.06, .06, 0, 0, .06, .03, 1, .80, 0.0, .01)),
         'T5_HS': dict(name='The5ers High Stakes', size=1e5, fee=405, v=(.10, .05, 0, 3, .08, .04, 1, .80, 405 / 1e5, 0.0)),
         'FN_2S25': dict(name='FundedNext 2-Step $25k', size=2.5e4, fee=200, v=(.08, .05, 5, 0, .10, .05, 1, .80, 0.0, 0.0))}
PROFILES = {'CUR': B / 'Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json', 'PA': P / 'INPUTS-PANG.json', 'PB': P / 'INPUTS-PBNG.json', 'PC': P / 'INPUTS-PCNG.json'}
R = 0.005


def grids(firm):
    s = 0.6 if firm == 'FP_PRO' else (0.8 if firm == 'T5_HS' else 1.0)
    ch = [(R, Ld * s, Dr * s, Oc, Bf * s, Hc * s, 0.0, Tg) for Ld, Dr, Oc, Bf, Hc, Tg in itertools.product((0, .02, .03, .04), (0, .03, .04), (0, .025, .04), (0, .02), (0, .035, .045), (0, 1))]
    fu = [(R, Ld * s, Dr * s, Oc, Bf * s, Hc * s, Hf * s, 0.0) for Ld, Dr, Oc, Bf, Hc, Hf in itertools.product((0, .02, .03, .04), (0, .03, .04), (0, .025, .04), (0, .02), (0, .035, .045), (0, .01))]
    full = lambda g: np.array([list(x) + [0.0] + list(FIRMS[firm]['v']) for x in g], float)   # noqa: E731
    return full(ch), full(fu)


def params(firm, rules):
    return [float(x) for x in list(rules[:8]) + [0.0] + list(FIRMS[firm]['v'])]


def nrules(p): return sum(1 for x in p[1:8] if x > 0)
