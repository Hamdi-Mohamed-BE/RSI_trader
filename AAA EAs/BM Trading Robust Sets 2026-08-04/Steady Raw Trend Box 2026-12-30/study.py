"""Steady (STD_OLD_NAS = current one-click build) with NQ Box B2 REPLACED by the raw trend box (run.py native run). Lane built exactly like FTMO vs Exness All EAs
native_streams.py (NATSWAP mode: Best 1-Step 13 build.py lane(), R from the initial SL, 5-minute marks from FTMO US100 M1, weekend / holiday flat, US100 commission 0).
Control: the B2 lane rebuilt the same way from native-swap/nq-box-b2 must match the B2 trades inside STD_OLD_NAS. Sims = Profiles Swap NightFollow compare.py
(same engine, guard NEW_US2, 7/3 off, reserve / latch 2.5%, trailing floor, $100k, 0.5%, every weekday start 2022-01-03 -> 2025-12-15, paths from 2022 / 2025 / 2026)
+ the 2-Step engine and $25k by-June numbers (Steady 25k By June 2027 june.py functions). -> RESULTS.json"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc; FX = B / 'FTMO vs Exness All EAs 2026-12-26'
def mod(name, p):
    s = importlib.util.spec_from_file_location(name, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def build():
    NS = mod('ns', FX / 'native_streams.py'); BD = NS.BD; W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); pos0 = BD.positions; BR = NS.bars('FTMO')
    def positions(key):
        P = pos0(key)
        for p in P: p['sym'] = NS.CANON[p['sym']]
        return P
    BD.positions = positions; info = {}; lanes = {}
    for tag, root, key in (('B2 control', FX, 'nq-box-b2'), ('raw trend', H, 'nq-box-raw-tr')):
        BD.H = root; nm = f'../native-swap/{key}'; BD.NAME = {nm: 'nq-box-b2' if tag == 'B2 control' else 'nq-box-raw-tr'}; cs, st, med = BD.lane(nm, W, BR)
        lanes[tag] = cs; r = [BD.R(c) for c in cs]; w = sum(v > 0 for v in r)
        info[tag] = dict(trades=len(cs), R=round(sum(r), 1), PF=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), win=round(100 * w / len(r), 1), transform=st)
    base = json.loads((B / 'Profiles Swap NightFollow 2026-12-29/INPUTS-STD_OLD_NAS.json').read_text()); old = [c for c in base['candidates'] if c['ea'] == 'nq-box-b2']
    ro = [BD.R(c) for c in old]; info['B2 inside STD_OLD_NAS'] = dict(trades=len(old), R=round(sum(ro), 1))
    info['control_match'] = abs(len(old) - info['B2 control']['trades']) <= 1 and abs(sum(ro) - info['B2 control']['R']) < 1.0
    new = sorted([c for c in base['candidates'] if c['ea'] != 'nq-box-b2'] + lanes['raw trend'], key=lambda c: (c['op'], c['ea']))
    meta = {k: v for k, v in base.items() if k != 'candidates'}; meta['_note'] = 'STD_OLD_NAS with nq-box-b2 replaced by the raw trend box (Steady Raw Trend Box 2026-12-30)'
    (H / 'INPUTS-STD_RAWTR.json').write_text(json.dumps(dict(meta, candidates=new), separators=(',', ':')), encoding='utf-8')
    (H / 'INPUTS-STD_OLD_NAS.json').write_text(json.dumps(base, separators=(',', ':')), encoding='utf-8')
    # per-year R of the two lanes
    for tag in ('B2 control', 'raw trend'):
        y = {}
        for c in lanes[tag]: k = str(datetime.fromtimestamp(c['op'], UTC).year); y[k] = round(y.get(k, 0) + BD.R(c), 1)
        info[tag]['years'] = y
    info['profile'] = {n: dict(trades=len(cs), R=round(sum(BD.R(c) for c in cs), 1)) for n, cs in (('current', base['candidates']), ('raw trend swap', new))}
    print(json.dumps(info, indent=1)); return info


CP = mod('cp', B / 'Profiles Swap NightFollow 2026-12-29/compare.py'); CP.H = H
CP.V = {'Current Steady (B2)': ('STD_OLD_NAS', False, .025, .025, 0), 'Steady with raw trend box': ('STD_RAWTR', False, .025, .025, 0)}
def init(v): CP.init(v)
def one(a): return CP.one(a)
def pathjob(a): return CP.pathjob(a)


def sims():
    SM = mod('sm', B / 'Best Profile Search 2026-12-25/sim.py'); first = date(2022, 1, 3)
    starts = [first + __import__('datetime').timedelta(days=i) for i in range((date(2025, 12, 15) - first).days) if (first + __import__('datetime').timedelta(days=i)).weekday() < 5]
    OUT = {}
    for v in CP.V:
        with ProcessPoolExecutor(8, initializer=init, initargs=(v,)) as ex:
            res = list(ex.map(one, [(d, 100000, 0) for d in starts], chunksize=20))
            paths = ex.submit(pathjob, (('from2022', first), ('from2025', date(2025, 1, 1)), ('from2026', date(2026, 1, 1)))).result()
        OUT[v] = dict(history=SM.summ(res), paths=paths, per_start=res); print(v, OUT[v]['history']['all starts'], paths, flush=True)
    return OUT


if __name__ == '__main__':
    R = dict(lanes=build()); R['sims'] = sims(); (H / 'RESULTS.json').write_text(json.dumps(R), encoding='utf-8'); print('DONE')
