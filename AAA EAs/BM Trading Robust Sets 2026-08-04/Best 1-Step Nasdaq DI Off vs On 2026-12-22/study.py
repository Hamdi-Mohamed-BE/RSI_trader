"""2026-12-22 owner: "show me profile results with DI on and OFF, i want to see the difference, full diff".
Lanes: native runs of run.py (installed Nasdaq 5M EA, only InpRequireDIAgreement differs), built with the profile's own lane() (Best 1-Step 13 Since 2019 build.py: 1R = initial stop,
5-minute marks, weekend / holiday flat), from 2020-01-01. Profile = the installed 12-EA build (Best 1-Step Add RS Donchian 2026-12-21/INPUTS-CUR.json) with its Nasdaq 5M lane replaced.
Parity check: the fresh DI ON lane must match the profile's current Nasdaq lane. Sims: FTMO 1-Step 0.5% challenge MC guard / no guard (engine of Best 1-Step USDJPY Replace 2026-12-21,
2020-01-01 -> 2026-12-15, $100k) and the $10k start-date replay (Best 1-Step 2024 Path 2026-12-21/compare10k.py logic, every 5th weekday). In-sample.
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" stream | sims | path"""
import importlib.util, json, sys, statistics
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; N5 = 'nasdaq-5m-candle-momentum'
def load(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
M = load('rep', B / 'Best 1-Step USDJPY Replace 2026-12-21/study.py'); M.H = H


def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def stats(cs):
    cs = sorted(cs, key=lambda c: c['cl'] or c['op']); r = [R(c) for c in cs]; eq = pk = dd = 0.0; day = defaultdict(float); yr = defaultdict(float); yn = defaultdict(int)
    for c, v in zip(cs, r):
        eq += v; pk = max(pk, eq); dd = max(dd, pk - eq); d = datetime.fromtimestamp(c['cl'] or c['op'], timezone.utc); day[d.date()] += v; yr[d.year] += v; yn[d.year] += 1
    t0, t1 = min(c['op'] for c in cs), max(c['op'] for c in cs); mo = (t1 - t0) / 86400 / 30.4375; td = (t1 - t0) / 86400 * 252 / 365.25
    w = [v for v in r if v > 0]; l = [v for v in r if v < 0]; ls = run = 0
    for v in r: run = run + 1 if v < 0 else 0; ls = max(ls, run)
    return dict(trades=len(r), per_month=round(len(r) / mo, 1), per_day=round(len(r) / td, 2), r=round(sum(r), 1), pct_at_05=round(sum(r) * 0.5, 1), pf=round(sum(w) / -sum(l), 3),
                win=round(100 * len(w) / len(r), 1), avg_r=round(sum(r) / len(r), 3), closed_dd_r=round(dd, 1), worst_day_r=round(min(day.values()), 2), best_day_r=round(max(day.values()), 2),
                longest_losing_run=ls, years={y: [yn[y], round(yr[y], 1)] for y in sorted(yr)})


def stream():
    BD = load('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD.H = H; W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = BD.bars()
    base = json.loads((B / 'Best 1-Step Add RS Donchian 2026-12-21/INPUTS-CUR.json').read_text(encoding='utf-8')); t0 = base['year_begin_epoch']
    old = [c for c in base['candidates'] if c['ea'] == N5]; rest = [c for c in base['candidates'] if c['ea'] != N5]; out = dict(OLD_LANE=stats(old))
    for tag in ('dion', 'dioff'):
        BD.NAME[tag] = N5; cs, st, med = BD.lane(tag, W, BR); cs = [c for c in cs if c['op'] >= t0]; out[tag.upper() + '_LANE'] = dict(stats(cs), transform=st)
        x = sorted(rest + cs, key=lambda c: (c['op'], c['ea'])); out[tag.upper()] = stats(x)
        for n in (tag.upper(), tag.upper() + 'NG'): (H / f'INPUTS-{n}.json').write_text(json.dumps(dict(base, candidates=x, _note=base['_note'] + f'; Nasdaq 5M lane = fresh native {tag}'), separators=(',', ':')), encoding='utf-8')
    a = {(c['op'], c['side']) for c in old}; b = {(c['op'], c['side']) for c in json.loads((H / 'INPUTS-DION.json').read_text())['candidates'] if c['ea'] == N5}
    out['parity_dion_vs_profile_lane'] = dict(profile=len(a), fresh=len(b), same_entry_minute_and_side=len(a & b))
    (H / 'STREAMS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for k, v in out.items(): print(k, json.dumps({q: w for q, w in v.items() if q not in ('years', 'transform')}) if isinstance(v, dict) else v)


def run_job(j): return M.job(j)   # top-level wrapper: ProcessPool cannot pickle a function of the spec-loaded 'rep' module


JOBS = [('ch', 'DION'), ('ch', 'DIOFF'), ('ch', 'DIONNG'), ('ch', 'DIOFFNG')]


def sims():
    todo = [j for j in JOBS if not M.out_file(j).exists()]
    with ProcessPoolExecutor(4) as ex:
        for j in ex.map(run_job, todo): print('finished', *j, flush=True)


def path():
    C = load('c10', B / 'Best 1-Step 2024 Path 2026-12-21/compare10k.py'); import sys as _s; _s.argv = ['x', '5', 'DION,DIOFF']
    C.PROFILES.clear(); C.PROFILES.update(DION=('DI ON', str(H / 'INPUTS-DION.json')), DIOFF=('DI OFF', str(H / 'INPUTS-DIOFF.json')))
    for k, (_, f) in C.PROFILES.items(): C.P.SRC[k] = Path(f)
    print('use: python path10k.py')


if __name__ == '__main__': {'stream': stream, 'sims': sims, 'path': path}[sys.argv[1]]()
