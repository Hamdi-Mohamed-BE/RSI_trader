"""Search per PLAN.md: all configs on dev / val / OOS / all + one-step neighbours; writes SEARCH.json (per config stats) and ledgers for walk-forward (pre-OOS)."""
import json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import engine as E
H = Path(__file__).parent; W = dict(dev=('2020-01-02', '2023-12-24'), val=('2023-12-24', '2024-12-24'), oos=('2024-12-24', '2026-12-24'), all=('2020-01-02', '2026-12-24'))
D = {}


def init():
    for m in E.SPACE['DEC']: D[m] = E.Data(dec_min=m)


def one(c):
    tr = E.run(D[c['DEC']], c); return E.key(c), {w: E.stats(tr, *v) for w, v in W.items()}, [(x['op'], round(x['r'], 4)) for x in tr if x['op'] < 1735000000]


if __name__ == '__main__':
    C = list(E.configs()); t = time.time(); res = {}; led = {}
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 10, initializer=init) as ex:
        for i, (k, s, l) in enumerate(ex.map(one, C, chunksize=50)):
            res[k] = s; led[k] = l
            if i % 5000 == 0: print(i, len(C), round(time.time() - t), flush=True)
    (H / 'SEARCH.json').write_text(json.dumps(res)); (H / 'LEDGERS_PREOOS.json').write_text(json.dumps(led)); print('DONE', len(res), round(time.time() - t))
