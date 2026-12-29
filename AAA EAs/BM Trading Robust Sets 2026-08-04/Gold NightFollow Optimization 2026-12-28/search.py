"""All configs (PLAN.md) on dev / val / oos / all -> SEARCH.json; pre-OOS ledgers for walk-forward -> LEDGERS_PREOOS.json (gitignored size)."""
import json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import engine as E
H = Path(__file__).parent; W = dict(dev=('2020-01-01', '2023-12-29'), val=('2023-12-29', '2024-12-29'), oos=('2024-12-29', '2026-12-29'), all=('2020-01-01', '2026-12-29'))
OOS0 = 1735430400  # 2024-12-29
D = None


def init():
    global D; D = E.Data()


def one(c):
    tr = E.run(D, c); m = tr['op'] < OOS0
    return E.key(c), {w: E.stats(tr, *v) for w, v in W.items()}, [(int(a), round(float(b), 4)) for a, b in zip(tr['op'][m], tr['r'][m])]


if __name__ == '__main__':
    C = list(E.configs()); t = time.time(); res = {}; led = {}
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 10, initializer=init) as ex:
        for i, (k, s, l) in enumerate(ex.map(one, C, chunksize=20)):
            res[k] = s; led[k] = l
            if i % 5000 == 0: print(i, len(C), round(time.time() - t), flush=True)
    (H / 'SEARCH.json').write_text(json.dumps(res)); (H / 'LEDGERS_PREOOS.json').write_text(json.dumps(led)); print('DONE', len(res), round(time.time() - t))
