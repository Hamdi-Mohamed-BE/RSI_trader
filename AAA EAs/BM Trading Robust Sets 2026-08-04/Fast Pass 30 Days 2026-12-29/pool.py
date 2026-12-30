"""Pool of 23 EA lanes on FTMO prices (PLAN.md) -> INPUTS-POOL.json, POOL.json"""
import importlib.util, json
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; FE = B / 'FTMO vs Exness All EAs 2026-12-26'; SW = B / 'Profiles Swap NightFollow 2026-12-29'
s = importlib.util.spec_from_file_location('ns', FE / 'native_streams.py'); NS = importlib.util.module_from_spec(s); s.loader.exec_module(NS); BD = NS.BD
EXTRA = ['usdjpy-breakout-nyc', 'usdjpy-breakout-daily', 'nq-box-a1', 'noise-band-nasdaq', 'ema3', 'relative-strength', 'us100-orb-new-york-m30', 'fomc-gold']
COM = {'USTEC': 0.0, 'XAUUSD': 6.0, 'USDJPY': 5.0}
if __name__ == '__main__':
    base = json.loads((SW / 'INPUTS-STD_OLD_NAS.json').read_text()); cands = list(base['candidates'])
    cands += [c for c in json.loads((SW / 'INPUTS-STD_NEW.json').read_text())['candidates'] if c['ea'] == 'gold-nightfollow-b']
    W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); pos0 = BD.positions
    def positions(key):
        P = pos0(key)
        for p in P: p['sym'] = NS.CANON[p['sym']]
        return P
    BD.positions = positions; BR = NS.bars('FTMO'); info = {}
    for k in EXTRA:
        nm = f'{k}-FTMO'; BD.NAME = {nm: k}; cs, st, med = BD.lane(nm, W, BR)
        for c in cs: c['unit_commission'] -= COM[c['symbol']]
        r = [BD.R(c) for c in cs]; info[k] = dict(trades=len(cs), R=round(sum(r), 1), PF=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), transform=st); print(k, info[k], flush=True)
        cands += cs
    # no re-sort: keep the original stream order (ties at the same second replay exactly as in the earlier studies)
    (H / 'INPUTS-POOL.json').write_text(json.dumps(dict(year_begin_epoch=base['year_begin_epoch'], year_end_exclusive_epoch=base['year_end_exclusive_epoch'], window=base['window'],
                                                         candidates=cands, _note='Fast Pass pool (pool.py)'), separators=(',', ':')), encoding='utf-8')
    from collections import Counter
    info['_counts'] = Counter(c['ea'] for c in cands); (H / 'POOL.json').write_text(json.dumps(info, indent=1)); print(info['_counts'])
