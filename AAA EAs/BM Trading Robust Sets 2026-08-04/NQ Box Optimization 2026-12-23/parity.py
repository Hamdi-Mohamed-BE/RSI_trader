import json, sys, numpy as np
from engine import load, run_many, RAW, RAW_TR, H
E = load(); R, _ = run_many(E['G'], E['F'], E['early'], E['dow'], E['dtr'], E['vol'], E['gap'], E['boxr'], E['boxm'], np.array([RAW, RAW_TR]))
rb = H.parent / 'Reels Batch 2026-12-23'
for c, n in enumerate(('NQBOX', 'NQBOX_TR')):
    T = json.load(open(rb / f'trades-{n}.json')); x = R[c][~np.isnan(R[c])]
    print(n, 'engine', len(x), round(float(x.sum()), 2), '| replay', len(T), round(sum(t['r'] for t in T), 2))
