"""Stage C search: per config dev / val / oos / all stats + compact walk-forward window stats (n, sum, sum of squares per fold window) instead of full ledgers."""
import json, sys, time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import engine as E
H = Path(__file__).parent; W = dict(dev=('2020-01-01', '2023-12-29'), val=('2023-12-29', '2024-12-29'), oos=('2024-12-29', '2026-12-29'), all=('2020-01-01', '2026-12-29'))
WF0, OOS0 = 1577836800, 1735430400; FOLDS = []; t0 = WF0 + 1095 * 86400
while t0 < OOS0: FOLDS.append((t0 - 1095 * 86400, t0, t0, min(OOS0, t0 + 365 * 86400))); t0 += 365 * 86400
WINS = sorted({(a, b) for f in FOLDS for a, b in ((f[0], f[1]), (f[2], f[3]))}); D = None


def init():
    global D; D = E.Data()


def one(c):
    tr = E.run(D, c); op = tr['op']; r = tr['r']; ws = []
    for a, b in WINS:
        x = r[(op >= a) & (op < b)]; ws.append((int(len(x)), round(float(x.sum()), 5), round(float((x * x).sum()), 5)))
    return E.key(c), {w: E.stats(tr, *v) for w, v in W.items()}, ws


if __name__ == '__main__':
    C = list(E.configs()); t = time.time(); res = {}; wf = {}
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 10, initializer=init) as ex:
        for i, (k, s, w) in enumerate(ex.map(one, C, chunksize=50)):
            res[k] = s; wf[k] = w
            if i % 10000 == 0: print(i, len(C), round(time.time() - t), flush=True)
    (H / 'SEARCH.json').write_text(json.dumps(res)); (H / 'WFSTATS.json').write_text(json.dumps(dict(folds=FOLDS, windows=WINS, stats=wf))); print('DONE', len(res), round(time.time() - t))
