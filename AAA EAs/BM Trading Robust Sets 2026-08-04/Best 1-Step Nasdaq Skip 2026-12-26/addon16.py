"""2026-12-26 owner: "also to this profile add the usdjpy breakout EA mixed version with both NYC and daily range breakouts". Best Plus 16 = SK_ADD + USDJPY Breakout NYC (G7) +
USDJPY Breakout Daily (G8) lanes at full risk each (Aggressive Top EAs INPUTS-AGG lanes; merged EA slots = these EAs, PARITY_MERGED). Same engine / starts / 2026 path as addon.py.
-> ADDON16.json (SK_ADD16 guard / no guard / path2026; SK_CUR / SK_ADD from ADDON.json for the table)"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
sys.path.insert(0, str(H)); import addon as A   # importable name so the process pool can pickle A.init / A.one

if __name__ == '__main__':
    add = json.loads((H / 'INPUTS-SK_ADD.json').read_text()); agg = json.loads((B / 'Aggressive Top EAs 2026-12-24/INPUTS-AGG.json').read_text())
    lo, hi = add['year_begin_epoch'], add['year_end_exclusive_epoch']
    uj = [c for c in agg['candidates'] if c['ea'] in ('usdjpy-breakout-nyc', 'usdjpy-breakout-daily') and c['op'] >= lo and (c['cl'] or hi) < hi]
    print('USDJPY range lanes', len(uj))
    (H / 'INPUTS-SK_ADD16.json').write_text(json.dumps(dict(add, candidates=sorted(add['candidates'] + uj, key=lambda c: (c['op'], c['ea'])), _note='SK_ADD16')), encoding='utf-8')
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 10; SM = A.load('bps_sim0', A.BPS / 'sim.py'); OUT = {}
    starts = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 1)).days)) if d.weekday() < 5]
    for guard in (True, False):
        with ProcessPoolExecutor(W, initializer=A.init, initargs=('SK_ADD16',)) as ex: res = list(ex.map(A.one, [(d, guard) for d in starts], chunksize=20))
        name = f'SK_ADD16 {"guard" if guard else "no guard"}'; OUT[name] = SM.summ(res); print(name, json.dumps(OUT[name]['all starts']), flush=True)
    OUT['SK_ADD16 path2026'] = A.path2026('SK_ADD16'); print('path2026', json.dumps({a: (b['challenges'], b['paid'], b['net']) for a, b in OUT['SK_ADD16 path2026'].items()}), flush=True)
    (H / 'ADDON16.json').write_text(json.dumps(OUT, indent=1), encoding='utf-8'); print('saved')
