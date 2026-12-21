"""2026-12-15 owner: "Overnight Bias ORB, Morning Momentum use the new better versions": copy of Best 1-Step 13 Since 2019 2026-12-15/sims.py, streams from build_streams.py.
Baseline results = that folder (F1P-C13 / F1F-F13 / F1P-C13NG / F1F-C13), same engines and MC seed.
Original note: 2026-12-15 owner: "revert the profile as it was after the first audit" (13 EAs, commit 09ec1a685, DI ON default): copy of Best 1-Step Since 2019 2026-12-15 for that roster.
FTMO 1-Step sims of BEST1STEP-20261215 on the since-2019 stream (owner 2026-12-15). Same frozen engines as Best 1-Step Audit Fixes 2026-12-11/guard_a.py
(f1_profile guard, FTMO install settings: floor buffer OFF, withdrawals accepted = REINSTALL, every EA 0.5%), $100k, 2,000 MC paths of 28-day blocks.
Sim history starts 2019-07-16 (first Exness USTEC / UK100 day; before that only the gold / USDJPY EAs exist), ends 2026-12-15 exclusive.
Split (Calyx Research Pipeline/data_split.py, 2019-01-01 -> 2026-12-15): dev to 2023-12-15, validation to 2024-12-15, OOS 2024-12-15 -> 2026-12-15.
Guard models:
  INSTALLED (main) = the guard as installed 2026-12-14/15: per-entry cap 0.5% of the CURRENT balance (lots from the balance), total open stop risk <= 2.5% of the
                     current balance (FTMOOpenRiskPercent), same symbol <= 3 x the per-entry cap; everything else as the frozen model.
  FROZEN (check)    = the 2026-11 model used by every earlier Best 1-Step result: cap 0.5% of the starting balance, total 4.5 x and symbol 3 x that cap.
No guard (NG) = FTMO rules + margin only, lots 0.5% of the current balance (INSTALLED) as the no-guard package.
Jobs: ch C13 / ch C13NG / fu F13 (installed) + ch C13FZ / fu F13FZ (frozen).
NOTE: the engine (p7 setup) reads INPUTS-<job name>.json, not STREAM: C13 / F13 therefore read the full since-2019 stream; their history starts and MC blocks
begin 2019-07-16 (P.DATA_START, mc_pool), so trades before that are never reached. C13NG / C13FZ / F13FZ read copies of C13S / F13S (from 2019-07-16). Run from AAA EAs/EA store: uv run --with pandas --with numpy python "<this>" [workers]"""
import inspect, json, sys, textwrap
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
H = Path(__file__).resolve().parent; B = H.parent; AFD = B / 'Best 1-Step Audit Fixes 2026-12-11'
SIM_START, END = date(2019, 7, 16), date(2026, 12, 15)
SEG = {'dev': (SIM_START, date(2023, 12, 15)), 'val': (date(2023, 12, 15), date(2024, 12, 15)), 'oos': (date(2024, 12, 15), END), 'all': (SIM_START, END)}
STREAM = {n: n for n in ('C13OM', 'C13OMNG', 'F13OM', 'C13OMN', 'C13OMNNG', 'F13OMN')}
JOBS = [('fu', 'F13OM'), ('fu', 'F13OMN'), ('ch', 'C13OM'), ('ch', 'C13OMN'), ('ch', 'C13OMNG'), ('ch', 'C13OMNNG')]   # ONB + MOM versions (build_mix.py)
OLD = "m.cap_now = m.C * r; lot, requested = L.guard_lots(m.eq, row['unit_risk'], spec, min(m.cap_now, m.eq * r))"
NEW = "m.cap_now = m.balance * r; lot, requested = L.guard_lots(m.balance, row['unit_risk'], spec, m.cap_now)"
OLD2 = "lot = requested = unguarded_lots(m.eq, row['unit_risk'], spec, r)"
NEW2 = "lot = requested = unguarded_lots(m.balance, row['unit_risk'], spec, r)"
LIM_OLD = "if total + risk > 225 * m * k + 1e-7: return 'aggregate_initial_risk'"
LIM_NEW = "if total + risk > 0.025 * self.balance + 1e-7: return 'aggregate_initial_risk'"


def prague(d): return datetime(d.year, d.month, d.day, tzinfo=ZoneInfo('Europe/Prague')).timestamp()


def streams():
    for src, dst in (('C13', 'C13S'), ('F13', 'F13S')):
        d = json.loads((H / f'INPUTS-{src}.json').read_text(encoding='utf-8')); t0 = prague(SIM_START)
        d.update(window=[SIM_START.isoformat(), END.isoformat()], year_begin_epoch=t0, candidates=[c for c in d['candidates'] if c['op'] >= t0],
                 _note=d['_note'] + '; FTMO sims from 2019-07-16')
        (H / f'INPUTS-{dst}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8'); print(dst, len(d['candidates']))


def patch(mod, fn, pairs):
    src = textwrap.dedent(inspect.getsource(fn))
    for a, b in pairs: assert src.count(a) == 1, a; src = src.replace(a, b)
    ns = dict(vars(mod)); exec(src, ns); return ns[fn.__name__]


def engines(name):
    sys.path.insert(0, str(AFD)); import guard_a as GA
    g = GA.G(); g.H = H; S, F1 = g.engines(); C = S.C; P = C.P; I = C.I
    P.DATA_START, P.DATA_END = SIM_START, END; I.HIST_LAST_START = END - timedelta(days=365); S.SEG = SEG; F1.FLOOR_BUFFER = -1.0; F1.R = H
    first_monday = SIM_START + timedelta(days=(7 - SIM_START.weekday()) % 7)
    C.mc_pool = patch(C, C.mc_pool, [('date(2021, 10, 11)', f'date({first_monday.year}, {first_monday.month}, {first_monday.day})')])
    if not name.endswith('FZ'):
        C.open_position = patch(C, C.open_position, [(OLD, NEW), (OLD2, NEW2)])
        F1.Profile.limits = patch(F1, F1.Profile.limits, [(LIM_OLD, LIM_NEW)])
    g.STREAMS[name] = H / f'INPUTS-{STREAM[name]}.json'; S.CANDIDATES[name] = dict(label=name, guard=not name.endswith('NG'), risks=('0.50',), members=None)
    return g, S, F1


def run(job):
    kind, name = job; g, S, F1 = engines(name)
    if kind == 'ch': F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return job


def out_file(j): return H / (f'F1P-{j[1]}-0.50.json' if j[0] == 'ch' else f'F1F-{j[1]}-0.50-REINSTALL.json')


if __name__ == '__main__':
    if sys.argv[1:2] == ['streams']: streams(); sys.exit()
    todo = [j for j in JOBS if not out_file(j).exists()]
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 5) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
