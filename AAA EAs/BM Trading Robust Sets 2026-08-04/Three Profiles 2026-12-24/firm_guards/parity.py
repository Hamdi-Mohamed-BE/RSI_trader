"""firm_engine with FTMO 2-Step parameters vs the frozen 2-Step engine (rules with Ld = 0; the old engine never used Ld)."""
import importlib.util, sys, numpy as np
from pathlib import Path
from common import H, B, FIRMS
sys.path.insert(0, str(B / 'Best 1-Step FTMO 2-Step 2026-12-23')); import engine as OLD   # noqa: E402
import firm_engine as NEW   # noqa: E402
E = NEW.load(); first = np.searchsorted(E['day'], np.arange(E['nd'] + 1)); A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr'])
bad = 0; n = 0
for rules in ((.005, 0, 0, .025, 0, 0, 0, 1), (.005, 0, .03, 0, .02, .035, 0, 0), (.005, 0, 0, 0, 0, 0, 0, 0)):
    for mode in (0, 1):
        for s in range(0, E['nd'] - 1100, 37):
            po = np.array(list(rules) + [0.0]); pn = np.array(list(rules) + [0.0] + list(FIRMS['FTMO_2S']['v']))
            a = OLD.run(*A, first[s], s, 365 if mode == 0 else 1096, mode, po, np.zeros((60, 2))); oo = np.zeros((60, 2)); on = np.zeros((60, 2))
            a = OLD.run(*A, first[s], s, 365 if mode == 0 else 1096, mode, po, oo); b = NEW.run(*A, first[s], s, 365 if mode == 0 else 1096, mode, pn, on)
            n += 1; bad += int(a != b or not np.allclose(oo, on))
print('parity runs', n, 'mismatches', bad)
