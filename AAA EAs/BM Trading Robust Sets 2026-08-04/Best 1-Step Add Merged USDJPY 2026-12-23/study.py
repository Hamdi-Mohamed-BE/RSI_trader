"""2026-12-23 owner: "if we use current profile as it is + the mixed G7 and G8 usdjpy EA on full risk what will be the results on ftmo show me full".
ADDMF = installed Best 1-Step (12 EAs, Donchian swap build; stream Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json) + merged USDJPY range EA,
both slots ('usdjpy-breakout-nyc' = G7, 'usdjpy-breakout-daily' = G8) at the FULL 0.5% each (owner: full risk). Lanes = the native profile-format
G7 / G8 lanes of Best 1-Step USDJPY Merged 2026-12-20 (INPUTS-NEWF). USDJPY London stays. Same engines / window / 30-day payout cycle as
Best 1-Step Add ETH Trend 2026-12-23 (FTMO 1-Step guard as installed, $100k, 0.5%, REINSTALL funded, MC 2,000, 2020-01-01 -> 2026-12-15).
CUR results reused from that study's baseline (same engines). In-sample; no weekend / news closes modelled for the lanes beyond the native runs.
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" streams | sims [workers]"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
BASE = B / 'Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json'; MG = B / 'Best 1-Step USDJPY Merged 2026-12-20/INPUTS-NEWF.json'
NYC, DAILY = 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily'


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


ETHS = load('eths', B / 'Best 1-Step Add ETH Trend 2026-12-23/study.py'); summary = ETHS.summary; ETHS.H = H
YR = lambda y: int(datetime(y, 1, 1, tzinfo=timezone.utc).timestamp())


def streams():
    base = json.loads(BASE.read_text(encoding='utf-8')); t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']
    lanes = [c for c in json.loads(MG.read_text(encoding='utf-8'))['candidates'] if c['ea'] in (NYC, DAILY) and t0 <= c['op'] < t1]
    cs = sorted(base['candidates'] + lanes, key=lambda c: (c['op'], c['ea'])); info = dict(lanes={}, profiles={})
    for k, l in (('G7', [c for c in lanes if c['ea'] == NYC]), ('G8', [c for c in lanes if c['ea'] == DAILY]), ('MERGED', lanes)):
        info['lanes'][k] = dict(all=summary(l), years={str(y): summary(l, YR(y), YR(y + 1)).get('total_r') for y in range(2020, 2027)})
    for k, x in (('CUR', base['candidates']), ('ADDMF', cs)):
        info['profiles'][k] = dict(eas=len({c['ea'] for c in x}), all=summary(x), years={str(y): summary(x, YR(y), YR(y + 1)).get('total_r') for y in range(2020, 2027)})
    d = dict(base, candidates=cs, _note=base['_note'] + '; 2026-12-23 ADDMF = + merged USDJPY full per slot (Best 1-Step Add Merged USDJPY 2026-12-23)')
    for n in ('ADDMF', 'ADDMFNG'): (H / f'INPUTS-{n}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(info, indent=1))


def job(j):
    ETHS.H = H; return ETHS.job(j)


JOBS = [('fu', 'ADDMF'), ('ch', 'ADDMF'), ('ch', 'ADDMFNG')]


def sims(workers):
    todo = [j for j in JOBS if not ETHS.out_file(j).exists()]; print('todo', todo, flush=True)
    with ProcessPoolExecutor(workers) as ex:
        for j in ex.map(job, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'streams': streams()
    elif a == 'sims': sims(int(sys.argv[2]) if len(sys.argv) > 2 else 3)
