"""2026-12-21 owner: "show me ftmo sim results diff when we change usdjpy london with G7 and G8 and the mixed version all three version diff show me pass rate etc".
Profiles (owner rule: sims from 2020-01-01; the current profile is re-run on the same window so the comparison is fair):
  CUR = current Best 1-Step 12 EAs (stream C13S)                       RG7 = CUR - USDJPY London + G7 'USDJPY Breakout NYC' (0.5%)
  RG8 = CUR - USDJPY London + G8 'USDJPY Breakout Daily' (0.5%)        RM  = CUR - USDJPY London + merged EA as built (both slots, half risk each, InpSlotRiskFactor 0.5)
  RMF = CUR - USDJPY London + merged EA, full 0.5% per slot            *NG = the same without the guard (challenge only)
Lanes: the G7 / G8 profile-format native lanes of Best 1-Step USDJPY Merged 2026-12-20 (INPUTS-NEWF, same build as the current-profile lanes). Half risk = unit_risk x2.
Engine: frozen sims.py of Best 1-Step 13 Since 2019 2026-12-15 (FTMO 1-Step guard as installed, $100k, every EA 0.5%, floor buffer OFF, REINSTALL funded, MC 2,000) with
SIM_START = 2020-01-01 and the data_split windows from 2020 (dev -> 2023-12-15, validation -> 2024-12-15, OOS -> 2026-12-15).
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" streams | sims [workers] | table"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; S13 = B / 'Best 1-Step 13 Since 2019 2026-12-15'; MG = B / 'Best 1-Step USDJPY Merged 2026-12-20'
START, END = date(2020, 1, 1), date(2026, 12, 15)
SEG = {'dev': (START, date(2023, 12, 15)), 'val': (date(2023, 12, 15), date(2024, 12, 15)), 'oos': (date(2024, 12, 15), END), 'all': (START, END)}
UJL = 'usdjpy-london-open-momentum'; NYC, DAILY = 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily'
PROFILES = ('CUR', 'RG7', 'RG8', 'RM', 'RMF')


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def streams():
    SM = load('s13', S13 / 'sims.py'); t0 = SM.prague(START)
    base = json.loads((S13 / 'INPUTS-C13S.json').read_text(encoding='utf-8')); cur = [c for c in base['candidates'] if c['op'] >= t0]
    lanes = [c for c in json.loads((MG / 'INPUTS-NEWF.json').read_text(encoding='utf-8'))['candidates'] if c['ea'] in (NYC, DAILY) and c['op'] >= t0]
    half = [dict(c, unit_risk=c['unit_risk'] * 2.0) for c in lanes]; rest = [c for c in cur if c['ea'] != UJL]
    sets = dict(CUR=cur, RG7=rest + [c for c in lanes if c['ea'] == NYC], RG8=rest + [c for c in lanes if c['ea'] == DAILY], RM=rest + half, RMF=rest + lanes)
    info = {}
    for k, cs in sets.items():
        cs = sorted(cs, key=lambda c: (c['op'], c['ea']))
        d = dict(base, candidates=cs, window=[START.isoformat(), END.isoformat()], year_begin_epoch=t0, _note=base['_note'] + f'; 2026-12-21 profile {k} from 2020-01-01 (Best 1-Step USDJPY Replace 2026-12-21)')
        for n in (k, k + 'NG'): (H / f'INPUTS-{n}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
        info[k] = dict(trades=len(cs), eas=sorted({c['ea'] for c in cs})); print(k, len(cs))
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8')


def job(j):
    kind, name = j; SM = load('s13', S13 / 'sims.py'); SM.H = H; SM.SIM_START, SM.END, SM.SEG = START, END, SEG; SM.STREAM[name] = name
    g, S, F1 = SM.engines(name)
    if kind == 'ch': F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return j


JOBS = [('fu', p) for p in PROFILES] + [('ch', p) for p in PROFILES] + [('ch', p + 'NG') for p in PROFILES]


def out_file(j): return H / (f'F1P-{j[1]}-0.50.json' if j[0] == 'ch' else f'F1F-{j[1]}-0.50-REINSTALL.json')


def sims(workers):
    todo = [j for j in JOBS if not out_file(j).exists()]; print('todo', todo, flush=True)
    with ProcessPoolExecutor(workers) as ex:
        for j in ex.map(job, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'streams': streams()
    elif a == 'sims': sims(int(sys.argv[2]) if len(sys.argv) > 2 else 6)
